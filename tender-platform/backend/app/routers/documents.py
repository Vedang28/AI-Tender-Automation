"""
Documents router — upload and status endpoints.
POST /api/v1/documents/upload
GET  /api/v1/documents/{tender_id}/status
"""
import os
import uuid
import json
from datetime import datetime
from typing import Optional

import redis
import structlog
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user, require_reviewer
from app.models.models import Tender, TenderDocument, TenderStatus, AuditLog, User
from app.schemas.schemas import DocumentUploadResponse, DocumentStatusResponse
from app.services import storage

router = APIRouter()
log = structlog.get_logger()

REDIS_URL    = os.environ.get("REDIS_URL", "redis://localhost:6379")
MAX_FILE_MB  = int(os.environ.get("MAX_FILE_SIZE_MB", "100"))
ALLOWED_MIME = {"application/pdf", "application/msword",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def _get_redis() -> redis.Redis:
    return redis.from_url(REDIS_URL, decode_responses=True)


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    request:     Request,
    file:        UploadFile = File(...),
    tender_name: Optional[str] = Form(None),
    db:          AsyncSession = Depends(get_db),
    current_user: User = Depends(require_reviewer),
):
    """
    Upload a tender document (PDF or DOCX).
    Stores the file in MinIO and triggers async OCR processing.
    """
    # ── Validate file type ────────────────────────────────────────
    content_type = file.content_type or ""
    if content_type not in ALLOWED_MIME:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"File type '{content_type}' not supported. Upload PDF or DOCX only."
        )

    # ── Read and validate file size ────────────────────────────────
    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_FILE_MB:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size {size_mb:.1f} MB exceeds the {MAX_FILE_MB} MB limit."
        )

    # ── Create Tender + TenderDocument records ─────────────────────
    tender = Tender(uploaded_by=current_user.id, title=tender_name or file.filename)
    db.add(tender)
    await db.flush()   # get tender.id without committing

    # MinIO object key: {tender_id}/{original_filename}
    storage_path = f"{tender.id}/{file.filename}"
    doc = TenderDocument(
        tender_id=tender.id,
        file_name=file.filename,
        storage_path=storage_path,
        mime_type=content_type,
        file_size_bytes=len(contents),
    )
    db.add(doc)

    # ── Audit log ──────────────────────────────────────────────────
    log_entry = AuditLog(
        tender_id=tender.id,
        user_id=current_user.id,
        action="DOCUMENT_UPLOADED",
        new_value=file.filename,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.add(log_entry)
    await db.commit()
    await db.refresh(tender)
    await db.refresh(doc)

    # ── Upload to MinIO ────────────────────────────────────────────
    try:
        storage.upload_file(
            bucket=storage.BUCKET_RAW,
            object_name=storage_path,
            data=contents,
            content_type=content_type,
        )
    except Exception as e:
        log.error("MinIO upload failed", tender_id=str(tender.id), error=str(e))
        await db.execute(
            update(Tender).where(Tender.id == tender.id).values(status=TenderStatus.FAILED)
        )
        await db.commit()
        raise HTTPException(status_code=500, detail="File storage failed. Please retry.")

    # ── Push to OCR queue ──────────────────────────────────────────
    r = _get_redis()
    event = {
        "tender_id": str(tender.id),
        "document_id": str(doc.id),
        "storage_path": storage_path,
        "mime_type": content_type,
        "file_name": file.filename,
        "uploaded_at": datetime.utcnow().isoformat(),
    }
    r.xadd("ocr:queue", event)
    log.info("Tender queued for OCR", tender_id=str(tender.id))

    return DocumentUploadResponse(
        tender_id=tender.id,
        document_id=doc.id,
        status=TenderStatus.UPLOADED,
        message="File uploaded successfully. OCR processing will begin shortly.",
    )


@router.get("/{tender_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(
    tender_id:    uuid.UUID,
    db:           AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Poll the processing status of a tender."""
    result = await db.execute(select(Tender).where(Tender.id == tender_id))
    tender = result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")

    # Get page count from document
    doc_result = await db.execute(
        select(TenderDocument).where(TenderDocument.tender_id == tender_id)
    )
    doc = doc_result.scalar_one_or_none()

    return DocumentStatusResponse(
        tender_id=tender.id,
        status=tender.status,
        page_count=doc.page_count if doc else None,
        processing_status=doc.processing_status if doc else None,
        updated_at=tender.updated_at,
    )
