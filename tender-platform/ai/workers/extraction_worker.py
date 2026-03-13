"""
Extraction Worker — LangGraph state machine processing the `extraction:queue`.
Glues together Chunker, Embedder, VectorStore, Extractor and Scorer.
"""
import os
import json
import asyncio
from datetime import datetime
from typing import TypedDict, List, Dict, Any, Annotated
import operator

import redis.asyncio as aioredis
import structlog
from minio import Minio
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker
from langchain_core.documents import Document
from langgraph.graph import StateGraph, END

import sys
from pathlib import Path

# Add backend directory to sys.path to resolve 'app' module
sys.path.append(str(Path(__file__).resolve().parent.parent.parent / "backend"))

from app.database import engine
from app.models.models import Tender, TenderStatus, ExtractedField, FieldStatus
from extraction.chunker import create_chunks
from extraction.vector_store import store_chunks
from extraction.field_extractor import extract_fields
from extraction.confidence_scorer import process_extraction

log = structlog.get_logger()

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")
MAX_RETRIES = int(os.environ.get("WORKER_MAX_RETRIES", "3"))
MINIO_URL = os.environ.get("MINIO_URL", "http://localhost:9000").replace("http://", "").replace("https://", "")
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "minioadmin123")
SECURE = os.environ.get("MINIO_URL", "http://localhost:9000").startswith("https://")
BUCKET_PARSED = os.environ.get("MINIO_BUCKET_PARSED", "tender-parsed-json")

AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

def get_minio_client():
    return Minio(MINIO_URL, access_key=MINIO_ACCESS_KEY, secret_key=MINIO_SECRET_KEY, secure=SECURE)

# ── LangGraph State Definition ────────────────────────────────────────

class ExtractionState(TypedDict):
    tender_id: str
    parsed_path: str
    parsed_json: Dict[str, Any]
    chunks: List[Document]
    extracted_data: Dict[str, Any]
    scored_data: Dict[str, Any]
    use_fallback: bool
    retry_count: int
    error: str

# ── Node Functions ────────────────────────────────────────────────────

def load_parsed_text(state: ExtractionState) -> ExtractionState:
    log.info("Node: load_parsed_text", tender_id=state["tender_id"])
    minio_client = get_minio_client()
    response = minio_client.get_object(BUCKET_PARSED, state["parsed_path"])
    parsed_json = json.loads(response.read().decode('utf-8'))
    response.close()
    response.release_conn()
    return {"parsed_json": parsed_json}

def chunk_document(state: ExtractionState) -> ExtractionState:
    log.info("Node: chunk_document", tender_id=state["tender_id"])
    chunks = create_chunks(state["parsed_json"])
    return {"chunks": chunks}

def embed_and_store(state: ExtractionState) -> ExtractionState:
    log.info("Node: embed_and_store", tender_id=state["tender_id"], chunks=len(state["chunks"]))
    # This also acts as the retriever step for the overall architecture if we needed to filter
    # but for full extraction of relatively small tenders (< 100 pages), we pass all chunks
    store_chunks(state["tender_id"], state["chunks"])
    return {}

def extract_content(state: ExtractionState) -> ExtractionState:
    log.info("Node: extract_content", tender_id=state["tender_id"], use_fallback=state["use_fallback"])
    try:
        # We pass the top 30 chunks assuming they cover most critical info 
        # (could be optimized with a pre-search if docs are massive)
        context_chunks = state["chunks"][:30] 
        extracted_data = extract_fields(context_chunks, use_fallback=state["use_fallback"])
        return {"extracted_data": extracted_data, "error": ""}
    except Exception as e:
        log.error("LLM Extraction Error", error=str(e), tender_id=state["tender_id"])
        return {"error": str(e), "retry_count": state.get("retry_count", 0) + 1}

def score_confidence(state: ExtractionState) -> ExtractionState:
    log.info("Node: score_confidence", tender_id=state["tender_id"])
    scored_data = process_extraction(state["extracted_data"])
    return {"scored_data": scored_data}

# ── Edge Functions ────────────────────────────────────────────────────

def should_retry(state: ExtractionState) -> str:
    if state.get("error"):
        if state.get("retry_count", 0) < 2:
            return "retry_fallback"
        return "fail"
    return "score"

def enable_fallback(state: ExtractionState) -> ExtractionState:
    log.warning("Enabling LLM Fallback (Groq)", tender_id=state["tender_id"])
    return {"use_fallback": True}

# ── Build LangGraph ───────────────────────────────────────────────────

workflow = StateGraph(ExtractionState)

workflow.add_node("load_parsed", load_parsed_text)
workflow.add_node("chunker", chunk_document)
workflow.add_node("embedder", embed_and_store)
workflow.add_node("extractor", extract_content)
workflow.add_node("scorer", score_confidence)
workflow.add_node("enable_fallback", enable_fallback)

workflow.set_entry_point("load_parsed")
workflow.add_edge("load_parsed", "chunker")
workflow.add_edge("chunker", "embedder")
workflow.add_edge("embedder", "extractor")

workflow.add_conditional_edges(
    "extractor",
    should_retry,
    {
        "score": "scorer",
        "retry_fallback": "enable_fallback",
        "fail": END
    }
)

workflow.add_edge("enable_fallback", "extractor")
workflow.add_edge("scorer", END)

app_graph = workflow.compile()

# ── Worker DB Saves ───────────────────────────────────────────────────

async def save_to_db(tender_id: str, scored_data: dict, error: str = ""):
    async with AsyncSessionLocal() as session:
        if error:
            await session.execute(
                update(Tender).where(Tender.id == tender_id).values(status=TenderStatus.FAILED)
            )
            await session.commit()
            return

        fieldsToSave = scored_data.get("fields", [])
        has_needs_review = False
        
        for f in fieldsToSave:
            internal_status = f.get("internal_status", "AI_EXTRACTED")
            if internal_status == "NEEDS_REVIEW":
                has_needs_review = True
                
            db_status = FieldStatus.NEEDS_REVIEW if internal_status == "NEEDS_REVIEW" else FieldStatus.AI_EXTRACTED
            
            # Map standard fields
            ExtractedFieldModel = ExtractedField(
                tender_id=tender_id,
                field_key=f.get("field_key", "unknown"),
                field_label=f.get("field_key", "unknown").replace("_", " ").title(),
                ai_value=str(f.get("value")) if f.get("value") is not None else None,
                confidence_score=f.get("confidence_score"),
                source_page=f.get("source_page"),
                source_text=f.get("source_text"),
                status=db_status
            )
            session.add(ExtractedFieldModel)
            
        final_tender_status = TenderStatus.NEEDS_REVIEW if has_needs_review else TenderStatus.EXTRACTION_COMPLETE
        
        await session.execute(
            update(Tender).where(Tender.id == tender_id).values(status=final_tender_status)
        )
        await session.commit()


# ── Main Worker Loop ──────────────────────────────────────────────────

async def process_job(redis_client, job_id, data):
    tender_id = data.get("tender_id")
    parsed_path = data.get("parsed_path")
    
    log.info("Starting Extraction Pipeline", tender_id=tender_id)
    
    async with AsyncSessionLocal() as session:
        await session.execute(update(Tender).where(Tender.id == tender_id).values(status=TenderStatus.EXTRACTING))
        await session.commit()

    initial_state = {
        "tender_id": tender_id,
        "parsed_path": parsed_path,
        "use_fallback": False,
        "retry_count": 0,
        "error": ""
    }
    
    # Run the LangGraph
    final_state = app_graph.invoke(initial_state)
    
    # Save results to Postgres
    await save_to_db(tender_id, final_state.get("scored_data", {}), final_state.get("error", ""))
    
    if final_state.get("error"):
        log.error("Extraction Pipeline failed permanently", tender_id=tender_id, error=final_state["error"])
    else:
        log.info("Extraction Pipeline completed successfully", tender_id=tender_id)


async def main():
    r = await aioredis.from_url(REDIS_URL, decode_responses=True)
    stream_name = "extraction:queue"
    group_name = "extraction_group"
    consumer_name = f"worker-{os.getpid()}"
    
    log.info("Starting Extraction Worker", queue=stream_name)
    
    try:
        await r.xgroup_create(stream_name, group_name, id="0", mkstream=True)
    except Exception as e:
        if "BUSYGROUP Consumer Group name already exists" not in str(e):
            raise e
            
    while True:
        try:
            messages = await r.xreadgroup(group_name, consumer_name, {stream_name: ">"}, count=1, block=5000)
            
            for stream, msgs in messages:
                for msg_id, data in msgs:
                    retries = int(data.get("retry_count", 0))
                    try:
                        await process_job(r, msg_id, data)
                        await r.xack(stream_name, group_name, msg_id)
                    except Exception as e:
                        log.error("Extraction Job failed", msg_id=msg_id, error=str(e), retries=retries)
                        if retries < MAX_RETRIES:
                            data["retry_count"] = str(retries + 1)
                            await r.xadd(stream_name, data)
                        await r.xack(stream_name, group_name, msg_id)
                        
        except Exception as e:
            log.error("Worker generic error", error=str(e))
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
