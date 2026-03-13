from fastapi import APIRouter, Depends, HTTPException, Body
from typing import Dict, Any, List
from app.middleware.auth import require_permission, get_current_user
from app.database import get_db
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/tenders", tags=["fields"])

class StatusUpdate(BaseModel):
    status: str

@router.put("/{id}/fields/{key}/status")
def update_field_status(id: str, key: str, status_update: StatusUpdate, current_user = Depends(get_current_user), db = Depends(get_db)):
    """
    - body: { status: VERIFIED|FLAGGED|NEEDS_REVIEW }
    - enforce valid transitions only
    - write to audit_log
    """
    valid_statuses = {"VERIFIED", "FLAGGED", "NEEDS_REVIEW"}
    if status_update.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
        
    # TODO: Implement DB update and transition enforcement logic
    return {"message": "Status updated successfully"}

@router.post("/{id}/fields/bulk-verify")
def bulk_verify_fields(id: str, current_user = Depends(get_current_user), db = Depends(get_db)):
    """
    - only verify fields where confidence_score >= 85
    - return { verified: N, skipped: N, skipped_keys: [...] }
    """
    # TODO: Implement DB logic
    return {"verified": 0, "skipped": 0, "skipped_keys": []}

@router.get("/{id}/fields/progress")
def get_fields_progress(id: str, current_user = Depends(get_current_user), db = Depends(get_db)):
    """
    - return counts by status + ready_for_submission boolean
    - ready = true when no AI_EXTRACTED or NEEDS_REVIEW fields remain
    """
    # TODO: Implement DB query
    counts = {
        "AI_EXTRACTED": 0,
        "VERIFIED": 0,
        "NEEDS_REVIEW": 0,
        "FLAGGED": 0
    }
    ready_for_submission = counts["AI_EXTRACTED"] == 0 and counts["NEEDS_REVIEW"] == 0
    
    return {
        "counts": counts, 
        "ready_for_submission": ready_for_submission
    }
