"""
Exports router — Word (.docx), Excel (.xlsx) export generation.
Phase 2 Sprint 5 — multi-format export with MinIO storage and audit logging.

Endpoints:
  POST /api/v1/tenders/{id}/export          — generate exports
  GET  /api/v1/tenders/{id}/exports         — version history
  GET  /api/v1/tenders/{id}/exports/{eid}/download — fresh download URL
"""
import uuid
import structlog

from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.middleware.auth import get_current_user, require_any
from app.models.models import (
    Tender, ExtractedField, User, Export,
    AuditLog, TenderStatus, FieldStatus,
)
from app.schemas.schemas import (
    ExportRequest, ExportResponse, ExportListResponse, ExportDownloadResponse,
)
from app.services import storage
from app.services.export_service import ExportService

router = APIRouter()
log = structlog.get_logger()
export_svc = ExportService()

VALID_EXPORT_TYPES = {
    "word_technical",
    "word_commercial",
    "excel",
    "pdf_technical",
    "pdf_commercial",
}

CONTENT_TYPES = {
    "word_technical": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "word_commercial": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf_technical": "application/pdf",
    "pdf_commercial": "application/pdf",
}

FILE_EXTENSIONS = {
    "word_technical": ".docx",
    "word_commercial": ".docx",
    "excel": ".xlsx",
    "pdf_technical": ".pdf",
    "pdf_commercial": ".pdf",
}


# ──────────────────────────────────────────────────────────────────────
# POST /api/v1/tenders/{tender_id}/export
# ──────────────────────────────────────────────────────────────────────

@router.post(
    "/{tender_id}/export",
    response_model=List[ExportResponse],
    status_code=status.HTTP_201_CREATED,
)
async def export_tender(
    tender_id: uuid.UUID,
    body: ExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_any),
):
    """
    Generate one or more export files (Word Technical, Word Commercial,
    Excel) for an APPROVED tender. Uploads to MinIO and returns presigned
    download URLs valid for 2 hours.
    """
    # ── Validate export types ─────────────────────────────────────────
    invalid = set(body.export_types) - VALID_EXPORT_TYPES
    if invalid:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid export types: {', '.join(invalid)}. "
                   f"Valid: {', '.join(sorted(VALID_EXPORT_TYPES))}",
        )



    # ── Fetch tender with fields ──────────────────────────────────────
    result = await db.execute(
        select(Tender)
        .options(selectinload(Tender.fields))
        .where(Tender.id == tender_id)
    )
    tender = result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")

    # Tender must be APPROVED for export
    if tender.status != TenderStatus.APPROVED:
        raise HTTPException(
            status_code=400,
            detail=f"Tender status is '{tender.status.value}' — "
                   "export is only allowed after manager approval (status: APPROVED).",
        )

    # ── Prepare fields as dicts ───────────────────────────────────────
    fields_dict: dict = {}          # {field_key: best_value}
    fields_list: list[dict] = []    # for Excel sheet 1

    for f in tender.fields:
        best_value = f.human_value or f.ai_value or "N/A"
        fields_dict[f.field_key] = best_value
        fields_list.append({
            "field_key": f.field_key,
            "field_label": f.field_label or f.field_key.replace("_", " ").title(),
            "ai_value": f.ai_value or "",
            "human_value": f.human_value or "",
            "confidence_score": f.confidence_score,
            "status": f.status.value if f.status else "",
            "source_page": f.source_page,
            "source_text": f.source_text or "",
        })

    # Sort fields list by key for consistent ordering
    fields_list.sort(key=lambda x: x["field_key"])

    tender_meta = {
        "nit_number": tender.nit_number or "",
        "title": tender.title or "",
        "client_name": tender.client_name or "",
        **fields_dict,
    }

    # ── Fetch reviewer and manager names ──────────────────────────────
    reviewer_name = current_user.name
    manager_name = "Manager"  # Will be enhanced once approval table is wired

    # ── Determine version number ──────────────────────────────────────
    version_result = await db.execute(
        select(sa_func.coalesce(sa_func.max(Export.version), 0))
        .where(Export.tender_id == tender_id)
    )
    current_max_version = version_result.scalar() or 0
    new_version = current_max_version + 1

    # ── Generate each requested export ────────────────────────────────
    responses: list[ExportResponse] = []
    nit = tender.nit_number or str(tender.id)[:8]
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    for export_type in body.export_types:
        # Generate bytes
        if export_type == "word_technical":
            data = export_svc.generate_technical_review(
                tender_id=str(tender_id),
                fields=fields_dict,
                reviewer_name=reviewer_name,
                manager_name=manager_name,
                version=new_version,
            )
        elif export_type == "word_commercial":
            data = export_svc.generate_commercial_review(
                tender_id=str(tender_id),
                fields=fields_dict,
                reviewer_name=reviewer_name,
                manager_name=manager_name,
                version=new_version,
            )
        elif export_type == "excel":
            data = export_svc.generate_excel_export(
                tender_id=str(tender_id),
                fields=fields_list,
                tender_meta=tender_meta,
            )
        elif export_type == "pdf_technical":
            data = export_svc.generate_pdf_technical(
                tender_id=str(tender_id),
                fields=fields_dict,
                reviewer_name=reviewer_name,
                manager_name=manager_name,
                version=new_version,
            )
        elif export_type == "pdf_commercial":
            data = export_svc.generate_pdf_commercial(
                tender_id=str(tender_id),
                fields=fields_dict,
                reviewer_name=reviewer_name,
                manager_name=manager_name,
                version=new_version,
            )

        # Build filename and storage path
        ext = FILE_EXTENSIONS[export_type]
        filename = f"{nit}_{export_type}_v{new_version}_{timestamp}{ext}"
        storage_path = f"{tender.id}/{filename}"

        # Upload to MinIO
        try:
            storage.upload_file(
                bucket=storage.BUCKET_EXPORTS,
                object_name=storage_path,
                data=data,
                content_type=CONTENT_TYPES[export_type],
            )
        except Exception as e:
            log.error(
                "Export upload failed",
                error=str(e),
                tender_id=str(tender_id),
                export_type=export_type,
            )
            raise HTTPException(status_code=500, detail=f"Failed to save {export_type} export")

        # Create export record
        export_record = Export(
            tender_id=tender.id,
            export_type=export_type.upper(),
            version=new_version,
            storage_path=storage_path,
            generated_by=current_user.id,
        )
        db.add(export_record)
        await db.flush()  # get the id

        # Audit log
        audit = AuditLog(
            tender_id=tender.id,
            user_id=current_user.id,
            action="EXPORT_GENERATED",
            new_value=f"type={export_type}, version={new_version}, file={filename}",
        )
        db.add(audit)

        # Presigned URL (2 hours)
        download_url = storage.get_presigned_url(
            bucket=storage.BUCKET_EXPORTS,
            object_name=storage_path,
            expires_hours=2,
        )

        responses.append(ExportResponse(
            export_id=export_record.id,
            export_type=export_type,
            version=new_version,
            download_url=download_url,
            file_name=filename,
            generated_at=export_record.generated_at,
        ))

    await db.commit()

    log.info(
        "Exports generated",
        tender_id=str(tender_id),
        types=[r.export_type for r in responses],
        version=new_version,
    )
    return responses


# ──────────────────────────────────────────────────────────────────────
# GET /api/v1/tenders/{tender_id}/exports
# ──────────────────────────────────────────────────────────────────────

@router.get("/{tender_id}/exports", response_model=ExportListResponse)
async def list_exports(
    tender_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_any),
):
    """
    Returns the version history of all exports for this tender.
    """
    result = await db.execute(
        select(Export)
        .where(Export.tender_id == tender_id)
        .order_by(Export.version.desc(), Export.generated_at.desc())
    )
    exports = result.scalars().all()

    items: list[ExportResponse] = []
    for exp in exports:
        download_url = ""
        if exp.storage_path:
            try:
                download_url = storage.get_presigned_url(
                    bucket=storage.BUCKET_EXPORTS,
                    object_name=exp.storage_path,
                    expires_hours=2,
                )
            except Exception:
                download_url = ""

        items.append(ExportResponse(
            export_id=exp.id,
            export_type=exp.export_type or "",
            version=exp.version,
            download_url=download_url,
            file_name=exp.storage_path.split("/")[-1] if exp.storage_path else None,
            generated_at=exp.generated_at,
        ))

    return ExportListResponse(items=items, total=len(items))


# ──────────────────────────────────────────────────────────────────────
# GET /api/v1/tenders/{tender_id}/exports/{export_id}/download
# ──────────────────────────────────────────────────────────────────────

@router.get(
    "/{tender_id}/exports/{export_id}/download",
    response_model=ExportDownloadResponse,
)
async def download_export(
    tender_id: uuid.UUID,
    export_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_any),
):
    """
    Returns a fresh presigned MinIO URL for a specific export file (valid 2 hours).
    """
    result = await db.execute(
        select(Export).where(
            Export.id == export_id,
            Export.tender_id == tender_id,
        )
    )
    export = result.scalar_one_or_none()
    if not export:
        raise HTTPException(status_code=404, detail="Export not found")

    if not export.storage_path:
        raise HTTPException(status_code=404, detail="Export file not available")

    download_url = storage.get_presigned_url(
        bucket=storage.BUCKET_EXPORTS,
        object_name=export.storage_path,
        expires_hours=2,
    )

    # Audit log
    audit = AuditLog(
        tender_id=tender_id,
        user_id=current_user.id,
        action="EXPORT_DOWNLOADED",
        new_value=f"export_id={export_id}",
    )
    db.add(audit)
    await db.commit()

    file_name = export.storage_path.split("/")[-1] if export.storage_path else None

    return ExportDownloadResponse(
        download_url=download_url,
        file_name=file_name,
    )
