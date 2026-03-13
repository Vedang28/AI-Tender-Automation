from fastapi import APIRouter, Depends, HTTPException, Body
from typing import Dict, Any, List
from app.middleware.auth import require_permission, get_current_user
from app.database import get_db
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.models import ExtractedField, AuditLog, Tender, FieldStatus
import uuid
from datetime import datetime, timezone

router = APIRouter(prefix="/api/v1/tenders", tags=["fields"])

class StatusUpdate(BaseModel):
    status: str

class BulkVerifyRequest(BaseModel):
    field_keys: List[str]

# Valid transitions
VALID_TRANSITIONS = {
    "AI_EXTRACTED":  ["VERIFIED", "NEEDS_REVIEW", "FLAGGED"],
    "NEEDS_REVIEW":  ["VERIFIED", "FLAGGED"],
    "FLAGGED":       ["VERIFIED", "NEEDS_REVIEW"],
    "VERIFIED":      ["FLAGGED"],
    "NOT_FOUND":     [],
    "APPROVED":      [],
}

@router.put("/{id}/fields/{key}/status")
async def update_field_status(
    id: str,
    key: str,
    status_update: StatusUpdate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Fetch field
    result = await db.execute(
        select(ExtractedField).where(
            ExtractedField.tender_id == uuid.UUID(id),
            ExtractedField.field_key == key,
        )
    )
    field = result.scalar_one_or_none()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    valid_next = VALID_TRANSITIONS.get(field.status, [])
    if status_update.status not in valid_next:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition '{field.status}' → '{status_update.status}'. Valid: {valid_next}",
        )

    old_status = field.status
    field.status = status_update.status
    field.reviewed_by = current_user.id
    field.reviewed_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        tender_id=field.tender_id,
        user_id=current_user.id,
        action="FIELD_STATUS_CHANGED",
        field_key=key,
        old_value=old_status,
        new_value=status_update.status,
    ))
    await db.commit()
    return {"success": True, "field_key": key, "status": status_update.status}

@router.post("/{id}/fields/bulk-verify")
async def bulk_verify_fields(
    id: str,
    body: BulkVerifyRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ExtractedField).where(
            ExtractedField.tender_id == uuid.UUID(id),
            ExtractedField.field_key.in_(body.field_keys),
        )
    )
    fields = result.scalars().all()
    verified_keys = []
    skipped_keys = []
    for field in fields:
        confidence_ok = field.confidence_score is not None and field.confidence_score >= 85
        transition_ok = "VERIFIED" in VALID_TRANSITIONS.get(field.status, [])
        if confidence_ok and transition_ok:
            field.status = "VERIFIED"
            field.reviewed_by = current_user.id
            field.reviewed_at = datetime.now(timezone.utc)
            verified_keys.append(field.field_key)
        else:
            skipped_keys.append(field.field_key)
    if verified_keys:
        db.add(AuditLog(
            tender_id=uuid.UUID(id),
            user_id=current_user.id,
            action="BULK_VERIFY",
            new_value=f"Verified: {', '.join(verified_keys)}",
        ))
    await db.commit()
    return {
        "verified": len(verified_keys),
        "skipped": len(skipped_keys),
        "verified_keys": verified_keys,
        "skipped_keys": skipped_keys,
    }

@router.get("/{id}/fields/progress")
async def get_fields_progress(
    id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ExtractedField).where(ExtractedField.tender_id == uuid.UUID(id))
    )
    fields = result.scalars().all()
    counts = {
        "AI_EXTRACTED": 0,
        "NEEDS_REVIEW": 0,
        "VERIFIED": 0,
        "FLAGGED": 0,
        "NOT_FOUND": 0,
        "APPROVED": 0,
    }
    for f in fields:
        counts[f.status] = counts.get(f.status, 0) + 1
    total = len(fields)
    blocking = counts["AI_EXTRACTED"] + counts["NEEDS_REVIEW"]
    ready_for_submission = blocking == 0 and total > 0
    return {
        "total": total,
        "ai_extracted": counts["AI_EXTRACTED"],
        "needs_review": counts["NEEDS_REVIEW"],
        "verified": counts["VERIFIED"],
        "flagged": counts["FLAGGED"],
        "not_found": counts["NOT_FOUND"],
        "approved": counts["APPROVED"],
        "ready_for_submission": ready_for_submission,
    }
