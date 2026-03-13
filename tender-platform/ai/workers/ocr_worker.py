"""
OCR Worker — consumes from `ocr:queue` and processes documents.
"""
import os
import json
import time
import asyncio
from datetime import datetime

import redis.asyncio as aioredis
import structlog
from minio import Minio
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker

import sys
from pathlib import Path

# Add backend directory to sys.path to resolve 'app' module
sys.path.append(str(Path(__file__).resolve().parent.parent.parent / "backend"))

from app.database import engine
from app.models.models import Tender, TenderDocument, TenderStatus
from ingestion.ocr_engine import extract_text_from_pdf

log = structlog.get_logger()

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")
MAX_RETRIES = int(os.environ.get("WORKER_MAX_RETRIES", "3"))

MINIO_URL = os.environ.get("MINIO_URL", "http://localhost:9000").replace("http://", "").replace("https://", "")
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "minioadmin123")
SECURE = os.environ.get("MINIO_URL", "http://localhost:9000").startswith("https://")

BUCKET_RAW = os.environ.get("MINIO_BUCKET_RAW", "tender-raw-documents")
BUCKET_PARSED = os.environ.get("MINIO_BUCKET_PARSED", "tender-parsed-json")

AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

def get_minio_client():
    return Minio(MINIO_URL, access_key=MINIO_ACCESS_KEY, secret_key=MINIO_SECRET_KEY, secure=SECURE)

async def _set_tender_status(tender_id: str, document_id: str, tender_status: TenderStatus, doc_status: str, total_pages: int = None):
    async with AsyncSessionLocal() as session:
        # Update Tender
        await session.execute(
            update(Tender)
            .where(Tender.id == tender_id)
            .values(status=tender_status)
        )
        
        # Update Document
        doc_updates = {"processing_status": doc_status}
        if total_pages is not None:
            doc_updates["page_count"] = total_pages
        if doc_status == "COMPLETED":
            doc_updates["ocr_completed_at"] = datetime.utcnow()
            
        await session.execute(
            update(TenderDocument)
            .where(TenderDocument.id == document_id)
            .values(**doc_updates)
        )
        await session.commit()

async def process_job(redis_client, job_id, data):
    tender_id = data.get("tender_id")
    document_id = data.get("document_id")
    storage_path = data.get("storage_path")
    
    log.info("Starting OCR processing", tender_id=tender_id, document_id=document_id)
    
    try:
        await _set_tender_status(tender_id, document_id, TenderStatus.OCR_IN_PROGRESS, "PROCESSING")
        
        # 1. Download file from MinIO
        minio_client = get_minio_client()
        response = minio_client.get_object(BUCKET_RAW, storage_path)
        file_bytes = response.read()
        response.close()
        response.release_conn()
        
        # 2. Run OCR Engine
        log.info("Extracting text from PDF", tender_id=tender_id, size_bytes=len(file_bytes))
        result = extract_text_from_pdf(file_bytes)
        
        # 3. Save purely extracted JSON back to MinIO (for chunking later)
        json_data = json.dumps(result, ensure_ascii=False).encode("utf-8")
        parsed_path = f"{tender_id}/parsed_text.json"
        
        if not minio_client.bucket_exists(BUCKET_PARSED):
            minio_client.make_bucket(BUCKET_PARSED)
            
        minio_client.put_object(
            BUCKET_PARSED, parsed_path,
            io.BytesIO(json_data),
            length=len(json_data),
            content_type="application/json"
        )
        
        # 4. Update Database Status
        await _set_tender_status(tender_id, document_id, TenderStatus.OCR_COMPLETE, "COMPLETED", result["total_pages"])
        
        # 5. Push to extraction queue
        event = {
            "tender_id": tender_id,
            "parsed_path": parsed_path,
            "queued_at": datetime.utcnow().isoformat(),
        }
        await redis_client.xadd("extraction:queue", event)
        log.info("Successfully completed OCR and queued for extraction", tender_id=tender_id)
        
    except Exception as e:
        log.error("OCR processing failed", tender_id=tender_id, error=str(e))
        await _set_tender_status(tender_id, document_id, TenderStatus.FAILED, "FAILED")
        raise e

async def main():
    r = await aioredis.from_url(REDIS_URL, decode_responses=True)
    stream_name = "ocr:queue"
    group_name = "ocr_group"
    consumer_name = f"worker-{os.getpid()}"
    
    log.info("Starting OCR Worker", queue=stream_name)
    
    try:
        await r.xgroup_create(stream_name, group_name, id="0", mkstream=True)
    except Exception as e:
        if "BUSYGROUP Consumer Group name already exists" not in str(e):
            raise e
            
    while True:
        try:
            # Read from stream
            messages = await r.xreadgroup(group_name, consumer_name, {stream_name: ">"}, count=1, block=5000)
            
            for stream, msgs in messages:
                for msg_id, data in msgs:
                    retries = int(data.get("retry_count", 0))
                    
                    try:
                        await process_job(r, msg_id, data)
                        await r.xack(stream_name, group_name, msg_id)
                    except Exception as e:
                        log.error("Job failed", msg_id=msg_id, error=str(e), retries=retries)
                        if retries < MAX_RETRIES:
                            data["retry_count"] = str(retries + 1)
                            # Re-add to back of queue
                            await r.xadd(stream_name, data)
                        await r.xack(stream_name, group_name, msg_id)
                        
        except Exception as e:
            log.error("Worker generic error", error=str(e))
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
