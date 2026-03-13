from fastapi import APIRouter, Depends, HTTPException, Body
from app.middleware.auth import require_permission, get_current_user
from app.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.models import Approval, AuditLog, Tender, ExtractedField
import uuid
from datetime import datetime, timezone

router = APIRouter(prefix="/api/v1/tenders", tags=["approvals"])

class RejectRequest(Body):
    rejection_note: str

@router.post("/{id}/submit-for-approval")
async def submit_for_approval(
    id: str,
    current_user=Depends(require_permission(["reviewer"])),
    db: AsyncSession = Depends(get_db),
):
    # Check tender exists
    tender_result = await db.execute(
        select(Tender).where(Tender.id == uuid.UUID(id))
    )
    tender = tender_result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")

    # Check for blocking fields
    fields_result = await db.execute(
        select(ExtractedField).where(ExtractedField.tender_id == uuid.UUID(id))
    )
    fields = fields_result.scalars().all()
    blocking_fields = [f.field_key for f in fields if f.status in ["AI_EXTRACTED", "NEEDS_REVIEW"]]
    if blocking_fields:
        raise HTTPException(status_code=400, detail={"blocking_fields": blocking_fields})

    # Get next version number
    existing_result = await db.execute(
        select(Approval).where(Approval.tender_id == uuid.UUID(id)).order_by(Approval.version.desc())
    )
    existing = existing_result.scalars().first()
    next_version = (existing.version + 1) if existing else 1

    # Update tender status
    tender.status = "PENDING_APPROVAL"
    tender.updated_at = datetime.now(timezone.utc)

    # Create approval record
    approval = Approval(
        tender_id=uuid.UUID(id),
        submitted_by=current_user.id,
        submitted_at=datetime.now(timezone.utc),
        version=next_version,
    )
    db.add(approval)
    db.add(AuditLog(
        tender_id=uuid.UUID(id),
        user_id=current_user.id,
        action="SUBMITTED_FOR_APPROVAL",
        new_value=f"version={next_version}",
    ))
    await db.commit()
    await db.refresh(approval)
    return {
        "success": True,
        "approval_id": str(approval.id),
        "version": next_version,
        "message": "Submitted for manager approval",
    }

@router.post("/{id}/approve")
async def approve_tender(
    id: str,
    current_user=Depends(require_permission(["manager", "admin"])),
    db: AsyncSession = Depends(get_db),
):
    tender_result = await db.execute(
        select(Tender).where(Tender.id == uuid.UUID(id))
    )
    tender = tender_result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
    if tender.status != "PENDING_APPROVAL":
        raise HTTPException(status_code=400, detail=f"Tender is not pending approval. Status: {tender.status}")

    approval_result = await db.execute(
        select(Approval).where(Approval.tender_id == uuid.UUID(id)).order_by(Approval.version.desc())
    )
    approval = approval_result.scalars().first()
    if not approval:
        raise HTTPException(status_code=404, detail="No approval record found")

    approval.decision = "APPROVED"
    approval.reviewed_by = current_user.id
    approval.reviewed_at = datetime.now(timezone.utc)
    tender.status = "APPROVED"
    tender.updated_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        tender_id=uuid.UUID(id),
        user_id=current_user.id,
        action="TENDER_APPROVED",
    ))
    await db.commit()
    return {
        "success": True,
        "message": "Tender approved. Export is now available.",
    }

@router.post("/{id}/reject")
async def reject_tender(
    id: str,
    body: dict = Body(...),
    current_user=Depends(require_permission(["manager", "admin"])),
    db: AsyncSession = Depends(get_db),
):
    rejection_note = body.get("rejection_note", "")
    if not rejection_note or not rejection_note.strip():
        raise HTTPException(status_code=400, detail="rejection_note is required")

    tender_result = await db.execute(
        select(Tender).where(Tender.id == uuid.UUID(id))
    )
    tender = tender_result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
    if tender.status != "PENDING_APPROVAL":
        raise HTTPException(status_code=400, detail=f"Tender is not pending approval. Status: {tender.status}")

    approval_result = await db.execute(
        select(Approval).where(Approval.tender_id == uuid.UUID(id)).order_by(Approval.version.desc())
    )
    approval = approval_result.scalars().first()
    if not approval:
        raise HTTPException(status_code=404, detail="No approval record found")

    approval.decision = "REJECTED"
    approval.rejection_note = rejection_note.strip()
    approval.reviewed_by = current_user.id
    approval.reviewed_at = datetime.now(timezone.utc)
    tender.status = "NEEDS_REVISION"
    tender.updated_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        tender_id=uuid.UUID(id),
        user_id=current_user.id,
        action="TENDER_REJECTED",
        new_value=rejection_note.strip(),
    ))
    await db.commit()
    return {
        "success": True,
        "message": "Tender returned to reviewer for revision",
    }

@router.get("/{id}/approval-status")
async def get_approval_status(
    id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Approval).where(Approval.tender_id == uuid.UUID(id)).order_by(Approval.version.desc())
    )
    approval = result.scalars().first()
    if not approval:
        return {"approval": None}
    return {
        "approval": {
            "id": str(approval.id),
            "version": approval.version,
            "submitted_by": str(approval.submitted_by),
            "submitted_at": approval.submitted_at.isoformat(),
            "reviewed_by": str(approval.reviewed_by) if approval.reviewed_by else None,
            "reviewed_at": approval.reviewed_at.isoformat() if approval.reviewed_at else None,
            "decision": approval.decision,
            "rejection_note": approval.rejection_note,
        }
    }
