from fastapi import APIRouter, Depends, HTTPException, Body
from app.middleware.auth import require_permission, get_current_user
from app.database import get_db

router = APIRouter(prefix="/api/v1/tenders", tags=["approvals"])

@router.post("/{id}/submit-for-approval")
def submit_for_approval(id: str, current_user = Depends(require_permission(["reviewer"])), db = Depends(get_db)):
    """
    - role: reviewer
    - check no fields have status AI_EXTRACTED or NEEDS_REVIEW
    - if blocked: return 400 with { blocking_fields: [...] }
    - if ok: set tenders.status = PENDING_APPROVAL
    - insert into approvals table
    - write to audit_log
    """
    # TODO: Implement DB queries
    # blocking_fields = [f.key for f in fields if f.status in ["AI_EXTRACTED", "NEEDS_REVIEW"]]
    # if blocking_fields:
    #     raise HTTPException(status_code=400, detail={"blocking_fields": blocking_fields})
    return {"message": "Submitted for approval"}

@router.post("/{id}/approve")
def approve_tender(id: str, current_user = Depends(require_permission(["manager", "admin"])), db = Depends(get_db)):
    """
    - role: manager, admin
    - set tenders.status = APPROVED
    - update approvals record
    - write to audit_log
    """
    # TODO: Implement DB logic
    return {"message": "Tender approved"}

@router.post("/{id}/reject")
def reject_tender(id: str, rejection_note: str = Body(..., embed=True), current_user = Depends(require_permission(["manager", "admin"])), db = Depends(get_db)):
    """
    - role: manager, admin
    - body: { rejection_note: str } — required, 400 if empty
    - set tenders.status = NEEDS_REVISION
    - update approvals record
    - write to audit_log
    """
    if not rejection_note or not rejection_note.strip():
        raise HTTPException(status_code=400, detail="rejection_note is required")
        
    # TODO: Implement DB logic
    return {"message": "Tender rejected"}

@router.get("/{id}/approval-status")
def get_approval_status(id: str, current_user = Depends(get_current_user), db = Depends(get_db)):
    """
    - all roles
    - return current approvals record
    """
    # TODO: Fetch from DB
    return {"status": "PENDING_APPROVAL"}
