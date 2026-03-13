"""
Vector Store
Uses ChromaDB for vector storage and retrieval.
"""
import os
import chromadb
from chromadb.config import Settings
from langchain_community.vectorstores import Chroma
from typing import List
from langchain_core.documents import Document

from extraction.embedder import get_embedder

import structlog
log = structlog.get_logger()

CHROMA_HOST = os.environ.get("CHROMA_HOST", "localhost")
CHROMA_PORT = os.environ.get("CHROMA_PORT", "8000")

def get_chroma_client() -> chromadb.HttpClient:
    """Get ChromaDB HTTP client."""
    return chromadb.HttpClient(
        host=CHROMA_HOST,
        port=CHROMA_PORT,
        settings=Settings(allow_reset=True, anonymized_telemetry=False)
    )

def store_chunks(tender_id: str, chunks: List[Document]) -> Chroma:
    """
    Store chunks in a ChromaDB collection specific to the tender.
    Returns the LangChain Chroma vectorstore instance.
    """
    collection_name = f"tender_{tender_id.replace('-', '_')}"
    
    log.info("Storing chunks in VectorDB", collection=collection_name, chunk_count=len(chunks))
    
    client = get_chroma_client()
    embedder = get_embedder()
    
    # Use LangChain Chroma wrapper
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embedder,
        collection_name=collection_name,
        client=client
    )
    
    return vectorstore

def get_vectorstore(tender_id: str) -> Chroma:
    """Retrieve an existing VectorStore for a tender."""
    collection_name = f"tender_{tender_id.replace('-', '_')}"
    client = get_chroma_client()
    embedder = get_embedder()
    
    return Chroma(
        client=client,
        collection_name=collection_name,
        embedding_function=embedder
    )
