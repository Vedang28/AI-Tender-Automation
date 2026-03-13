# Sprint 6 — Enhanced Validation Workspace
## AI Tender Document Automation Platform
**Give this file to your IDE and say: "Create every file listed exactly as written."**

---

## How to use this file

Each section has the exact file path as a heading.
Create each file at that path with the code shown.
Run the DB migration first before starting the backend.

Import path assumptions from Phase 1:
- Auth middleware: `app.middleware.auth`
- DB session: `app.database.get_db`
- Models: `app.models`
- Redis: `app.core.redis`

---

## Step 1 — Run DB Migration First

Run this SQL directly on your PostgreSQL database before touching any code:

```sql
-- Add new tender status values
ALTER TYPE tender_status ADD VALUE IF NOT EXISTS 'PENDING_APPROVAL';
ALTER TYPE tender_status ADD VALUE IF NOT EXISTS 'NEEDS_REVISION';
ALTER TYPE tender_status ADD VALUE IF NOT EXISTS 'APPROVED';

-- Add new field status value
ALTER TYPE field_status ADD VALUE IF NOT EXISTS 'APPROVED';

-- Create approvals table
CREATE TABLE IF NOT EXISTS approvals (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tender_id       UUID NOT NULL REFERENCES tenders(id) ON DELETE CASCADE,
  submitted_by    UUID NOT NULL REFERENCES users(id),
  submitted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  reviewed_by     UUID REFERENCES users(id),
  reviewed_at     TIMESTAMPTZ,
  decision        VARCHAR(20),
  rejection_note  TEXT,
  version         INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_approvals_tender_id ON approvals(tender_id);

-- Verify tables exist
SELECT table_name FROM information_schema.tables
WHERE table_name IN ('approvals', 'tenders', 'extracted_fields', 'audit_log');
```

---

## File: backend/app/routers/fields.py

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import List
from app.database import get_db
from app.middleware.auth import require_permission, get_current_user
from app.models import ExtractedField, AuditLog, Tender
import uuid
from datetime import datetime, timezone

router = APIRouter(prefix="/api/v1/tenders", tags=["fields"])


# ─── Schemas ──────────────────────────────────────────────────────────────────

class FieldUpdateRequest(BaseModel):
    value: str

class FieldStatusRequest(BaseModel):
    status: str

class BulkVerifyRequest(BaseModel):
    field_keys: List[str]


# ─── Valid status transitions ─────────────────────────────────────────────────

VALID_TRANSITIONS = {
    "AI_EXTRACTED":  ["VERIFIED", "NEEDS_REVIEW", "FLAGGED"],
    "NEEDS_REVIEW":  ["VERIFIED", "FLAGGED"],
    "FLAGGED":       ["VERIFIED", "NEEDS_REVIEW"],
    "VERIFIED":      ["FLAGGED"],
    "NOT_FOUND":     [],
    "APPROVED":      [],
}


# ─── GET all fields for a tender ──────────────────────────────────────────────

@router.get("/{tender_id}/fields")
async def get_fields(
    tender_id: str,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ExtractedField)
        .where(ExtractedField.tender_id == uuid.UUID(tender_id))
        .order_by(ExtractedField.field_key)
    )
    fields = result.scalars().all()
    return [
        {
            "id": str(f.id),
            "field_key": f.field_key,
            "field_label": f.field_label,
            "ai_value": f.ai_value,
            "human_value": f.human_value,
            "confidence_score": f.confidence_score,
            "source_page": f.source_page,
            "source_text": f.source_text,
            "status": f.status,
            "reviewer_notes": f.reviewer_notes,
            "reviewed_by": str(f.reviewed_by) if f.reviewed_by else None,
            "reviewed_at": f.reviewed_at.isoformat() if f.reviewed_at else None,
        }
        for f in fields
    ]


# ─── PUT update field value ───────────────────────────────────────────────────

@router.put("/{tender_id}/fields/{field_key}")
async def update_field(
    tender_id: str,
    field_key: str,
    body: FieldUpdateRequest,
    user=Depends(require_permission("edit_fields")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ExtractedField).where(
            ExtractedField.tender_id == uuid.UUID(tender_id),
            ExtractedField.field_key == field_key,
        )
    )
    field = result.scalar_one_or_none()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    old_value = field.human_value or field.ai_value
    field.human_value = body.value
    field.reviewed_by = user.id
    field.reviewed_at = datetime.now(timezone.utc)

    audit = AuditLog(
        tender_id=uuid.UUID(tender_id),
        user_id=user.id,
        action="FIELD_UPDATED",
        field_key=field_key,
        old_value=old_value,
        new_value=body.value,
    )
    db.add(audit)
    await db.commit()

    return {"success": True, "field_key": field_key, "new_value": body.value}


# ─── PUT update field status ──────────────────────────────────────────────────

@router.put("/{tender_id}/fields/{field_key}/status")
async def update_field_status(
    tender_id: str,
    field_key: str,
    body: FieldStatusRequest,
    user=Depends(require_permission("verify_fields")),
    db: AsyncSession = Depends(get_db),
):
    allowed = ["VERIFIED", "FLAGGED", "NEEDS_REVIEW"]
    if body.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {allowed}",
        )

    result = await db.execute(
        select(ExtractedField).where(
            ExtractedField.tender_id == uuid.UUID(tender_id),
            ExtractedField.field_key == field_key,
        )
    )
    field = result.scalar_one_or_none()
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")

    valid_next = VALID_TRANSITIONS.get(field.status, [])
    if body.status not in valid_next:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Cannot transition '{field.status}' → '{body.status}'. "
                f"Valid next statuses: {valid_next}"
            ),
        )

    old_status = field.status
    field.status = body.status
    field.reviewed_by = user.id
    field.reviewed_at = datetime.now(timezone.utc)

    audit = AuditLog(
        tender_id=uuid.UUID(tender_id),
        user_id=user.id,
        action="FIELD_STATUS_CHANGED",
        field_key=field_key,
        old_value=old_status,
        new_value=body.status,
    )
    db.add(audit)
    await db.commit()

    return {"success": True, "field_key": field_key, "status": body.status}


# ─── POST bulk verify ─────────────────────────────────────────────────────────

@router.post("/{tender_id}/fields/bulk-verify")
async def bulk_verify(
    tender_id: str,
    body: BulkVerifyRequest,
    user=Depends(require_permission("verify_fields")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ExtractedField).where(
            ExtractedField.tender_id == uuid.UUID(tender_id),
            ExtractedField.field_key.in_(body.field_keys),
        )
    )
    fields = result.scalars().all()

    verified_keys = []
    skipped_keys = []

    for field in fields:
        confidence_ok = (
            field.confidence_score is not None
            and field.confidence_score >= 85
        )
        transition_ok = "VERIFIED" in VALID_TRANSITIONS.get(field.status, [])

        if confidence_ok and transition_ok:
            field.status = "VERIFIED"
            field.reviewed_by = user.id
            field.reviewed_at = datetime.now(timezone.utc)
            verified_keys.append(field.field_key)
        else:
            skipped_keys.append(field.field_key)

    if verified_keys:
        audit = AuditLog(
            tender_id=uuid.UUID(tender_id),
            user_id=user.id,
            action="BULK_VERIFY",
            new_value=f"Verified: {', '.join(verified_keys)}",
        )
        db.add(audit)

    await db.commit()

    return {
        "verified": len(verified_keys),
        "skipped": len(skipped_keys),
        "verified_keys": verified_keys,
        "skipped_keys": skipped_keys,
    }


# ─── GET progress ─────────────────────────────────────────────────────────────

@router.get("/{tender_id}/fields/progress")
async def get_progress(
    tender_id: str,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ExtractedField).where(
            ExtractedField.tender_id == uuid.UUID(tender_id)
        )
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
```

---

## File: backend/app/routers/approvals.py

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.middleware.auth import require_permission, get_current_user
from app.models import Approval, AuditLog, Tender, ExtractedField
import uuid
from datetime import datetime, timezone

router = APIRouter(prefix="/api/v1/tenders", tags=["approvals"])


# ─── Schemas ──────────────────────────────────────────────────────────────────

class RejectRequest(BaseModel):
    rejection_note: str


# ─── POST submit for approval ─────────────────────────────────────────────────

@router.post("/{tender_id}/submit-for-approval")
async def submit_for_approval(
    tender_id: str,
    user=Depends(require_permission("submit_approval")),
    db: AsyncSession = Depends(get_db),
):
    # Check tender exists
    tender_result = await db.execute(
        select(Tender).where(Tender.id == uuid.UUID(tender_id))
    )
    tender = tender_result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")

    # Check for blocking fields
    fields_result = await db.execute(
        select(ExtractedField).where(
            ExtractedField.tender_id == uuid.UUID(tender_id)
        )
    )
    fields = fields_result.scalars().all()

    blocking_fields = [
        f.field_key
        for f in fields
        if f.status in ["AI_EXTRACTED", "NEEDS_REVIEW"]
    ]

    if blocking_fields:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Cannot submit — unverified fields remain",
                "blocking_fields": blocking_fields,
            },
        )

    # Get next version number
    existing_result = await db.execute(
        select(Approval)
        .where(Approval.tender_id == uuid.UUID(tender_id))
        .order_by(Approval.version.desc())
    )
    existing = existing_result.scalars().first()
    next_version = (existing.version + 1) if existing else 1

    # Update tender status
    tender.status = "PENDING_APPROVAL"
    tender.updated_at = datetime.now(timezone.utc)

    # Create approval record
    approval = Approval(
        tender_id=uuid.UUID(tender_id),
        submitted_by=user.id,
        submitted_at=datetime.now(timezone.utc),
        version=next_version,
    )
    db.add(approval)

    # Audit log
    db.add(AuditLog(
        tender_id=uuid.UUID(tender_id),
        user_id=user.id,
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


# ─── POST approve ─────────────────────────────────────────────────────────────

@router.post("/{tender_id}/approve")
async def approve_tender(
    tender_id: str,
    user=Depends(require_permission("approve_tender")),
    db: AsyncSession = Depends(get_db),
):
    tender_result = await db.execute(
        select(Tender).where(Tender.id == uuid.UUID(tender_id))
    )
    tender = tender_result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")

    if tender.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail=f"Tender is not pending approval. Status: {tender.status}",
        )

    # Get latest approval record
    approval_result = await db.execute(
        select(Approval)
        .where(Approval.tender_id == uuid.UUID(tender_id))
        .order_by(Approval.version.desc())
    )
    approval = approval_result.scalars().first()
    if not approval:
        raise HTTPException(status_code=404, detail="No approval record found")

    approval.decision = "APPROVED"
    approval.reviewed_by = user.id
    approval.reviewed_at = datetime.now(timezone.utc)

    tender.status = "APPROVED"
    tender.updated_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        tender_id=uuid.UUID(tender_id),
        user_id=user.id,
        action="TENDER_APPROVED",
    ))

    await db.commit()

    return {
        "success": True,
        "message": "Tender approved. Export is now available.",
    }


# ─── POST reject ──────────────────────────────────────────────────────────────

@router.post("/{tender_id}/reject")
async def reject_tender(
    tender_id: str,
    body: RejectRequest,
    user=Depends(require_permission("approve_tender")),
    db: AsyncSession = Depends(get_db),
):
    if not body.rejection_note or not body.rejection_note.strip():
        raise HTTPException(
            status_code=400,
            detail="rejection_note is required and cannot be empty",
        )

    tender_result = await db.execute(
        select(Tender).where(Tender.id == uuid.UUID(tender_id))
    )
    tender = tender_result.scalar_one_or_none()
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")

    if tender.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail=f"Tender is not pending approval. Status: {tender.status}",
        )

    approval_result = await db.execute(
        select(Approval)
        .where(Approval.tender_id == uuid.UUID(tender_id))
        .order_by(Approval.version.desc())
    )
    approval = approval_result.scalars().first()
    if not approval:
        raise HTTPException(status_code=404, detail="No approval record found")

    approval.decision = "REJECTED"
    approval.rejection_note = body.rejection_note.strip()
    approval.reviewed_by = user.id
    approval.reviewed_at = datetime.now(timezone.utc)

    tender.status = "NEEDS_REVISION"
    tender.updated_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        tender_id=uuid.UUID(tender_id),
        user_id=user.id,
        action="TENDER_REJECTED",
        new_value=body.rejection_note.strip(),
    ))

    await db.commit()

    return {
        "success": True,
        "message": "Tender returned to reviewer for revision",
    }


# ─── GET approval status ──────────────────────────────────────────────────────

@router.get("/{tender_id}/approval-status")
async def get_approval_status(
    tender_id: str,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Approval)
        .where(Approval.tender_id == uuid.UUID(tender_id))
        .order_by(Approval.version.desc())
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
```

---

## File: backend/app/models.py (Approval model — add to existing models file)

```python
# ADD this class to your existing app/models.py file
# Do not replace the file — just add this class

import uuid as uuid_lib
from sqlalchemy import Column, String, Integer, Text, ForeignKey, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base  # import Base from wherever it is defined in Phase 1


class Approval(Base):
    __tablename__ = "approvals"

    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid_lib.uuid4)
    tender_id      = Column(UUID(as_uuid=True), ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False)
    submitted_by   = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    submitted_at   = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    reviewed_by    = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at    = Column(TIMESTAMP(timezone=True), nullable=True)
    decision       = Column(String(20), nullable=True)   # APPROVED | REJECTED
    rejection_note = Column(Text, nullable=True)
    version        = Column(Integer, nullable=False, default=1)
```

---

## File: backend/app/main.py (router registration — add these lines)

```python
# ADD these two lines to your existing main.py
# Find where the other routers are included and add these alongside them

from app.routers import fields, approvals

app.include_router(fields.router)
app.include_router(approvals.router)
```

---

## File: frontend/components/ProgressBar.tsx

```tsx
"use client";

import { useEffect, useState } from "react";

interface Progress {
  total: number;
  verified: number;
  needs_review: number;
  flagged: number;
  not_found: number;
  ai_extracted: number;
  ready_for_submission: boolean;
}

interface ProgressBarProps {
  tenderId: string;
  onProgressChange?: (progress: Progress) => void;
}

export function ProgressBar({ tenderId, onProgressChange }: ProgressBarProps) {
  const [progress, setProgress] = useState<Progress | null>(null);

  const fetchProgress = async () => {
    try {
      const res = await fetch(
        `/api/v1/tenders/${tenderId}/fields/progress`,
        {
          headers: {
            Authorization: `Bearer ${localStorage.getItem("access_token") ?? ""}`,
          },
        }
      );
      if (res.ok) {
        const data: Progress = await res.json();
        setProgress(data);
        onProgressChange?.(data);
      }
    } catch (e) {
      console.error("Failed to fetch progress", e);
    }
  };

  useEffect(() => {
    fetchProgress();
    const interval = setInterval(fetchProgress, 10000);
    return () => clearInterval(interval);
  }, [tenderId]);

  if (!progress) return null;

  const { total, verified, needs_review, flagged, not_found } = progress;
  const pct = (n: number) => (total > 0 ? (n / total) * 100 : 0);

  return (
    <div className="w-full px-4 py-3 bg-white border-b border-gray-200">
      {/* Label row */}
      <div className="flex justify-between items-center mb-2">
        <span className="text-sm font-semibold text-gray-700">
          {verified} / {total} fields verified
        </span>
        {progress.ready_for_submission ? (
          <span className="text-xs font-semibold text-green-700 bg-green-100 px-2 py-0.5 rounded-full">
            Ready to submit
          </span>
        ) : (
          <span className="text-xs text-amber-700 bg-amber-100 px-2 py-0.5 rounded-full">
            {progress.ai_extracted + needs_review} fields remaining
          </span>
        )}
      </div>

      {/* Segmented progress bar */}
      <div className="flex h-3 w-full rounded-full overflow-hidden bg-gray-100">
        {verified > 0 && (
          <div
            className="bg-green-500 transition-all duration-500"
            style={{ width: `${pct(verified)}%` }}
            title={`Verified: ${verified}`}
          />
        )}
        {needs_review > 0 && (
          <div
            className="bg-amber-400 transition-all duration-500"
            style={{ width: `${pct(needs_review)}%` }}
            title={`Needs review: ${needs_review}`}
          />
        )}
        {flagged > 0 && (
          <div
            className="bg-red-500 transition-all duration-500"
            style={{ width: `${pct(flagged)}%` }}
            title={`Flagged: ${flagged}`}
          />
        )}
        {not_found > 0 && (
          <div
            className="bg-gray-300 transition-all duration-500"
            style={{ width: `${pct(not_found)}%` }}
            title={`Not found: ${not_found}`}
          />
        )}
      </div>

      {/* Legend */}
      <div className="flex gap-4 mt-2 flex-wrap">
        <LegendDot color="bg-green-500"  label="Verified"      count={verified} />
        <LegendDot color="bg-amber-400"  label="Needs review"  count={needs_review} />
        <LegendDot color="bg-red-500"    label="Flagged"       count={flagged} />
        <LegendDot color="bg-gray-300"   label="Not found"     count={not_found} />
      </div>
    </div>
  );
}

function LegendDot({
  color,
  label,
  count,
}: {
  color: string;
  label: string;
  count: number;
}) {
  return (
    <div className="flex items-center gap-1">
      <div className={`w-2.5 h-2.5 rounded-full ${color}`} />
      <span className="text-xs text-gray-500">
        {label}: {count}
      </span>
    </div>
  );
}
```

---

## File: frontend/components/FieldStatusButtons.tsx

```tsx
"use client";

import { useState } from "react";

export type FieldStatus =
  | "AI_EXTRACTED"
  | "NEEDS_REVIEW"
  | "VERIFIED"
  | "FLAGGED"
  | "NOT_FOUND"
  | "APPROVED";

// Card border + background colour per status
export const STATUS_STYLE: Record<FieldStatus, string> = {
  VERIFIED:     "border-green-400 bg-green-50",
  FLAGGED:      "border-red-400   bg-red-50",
  NEEDS_REVIEW: "border-amber-400 bg-amber-50",
  AI_EXTRACTED: "border-blue-300  bg-blue-50",
  NOT_FOUND:    "border-gray-300  bg-gray-50",
  APPROVED:     "border-green-600 bg-green-100",
};

// Which statuses can a given status transition to
const VALID_TRANSITIONS: Record<FieldStatus, FieldStatus[]> = {
  AI_EXTRACTED:  ["VERIFIED", "NEEDS_REVIEW", "FLAGGED"],
  NEEDS_REVIEW:  ["VERIFIED", "FLAGGED"],
  FLAGGED:       ["VERIFIED", "NEEDS_REVIEW"],
  VERIFIED:      ["FLAGGED"],
  NOT_FOUND:     [],
  APPROVED:      [],
};

interface FieldStatusButtonsProps {
  tenderId: string;
  fieldKey: string;
  currentStatus: FieldStatus;
  userRole: string;
  onStatusChange: (fieldKey: string, newStatus: FieldStatus) => void;
}

export function FieldStatusButtons({
  tenderId,
  fieldKey,
  currentStatus,
  userRole,
  onStatusChange,
}: FieldStatusButtonsProps) {
  const [loading, setLoading] = useState(false);

  // Viewers cannot change status
  if (userRole === "viewer") return null;

  const validNext = VALID_TRANSITIONS[currentStatus] ?? [];
  if (validNext.length === 0) return null;

  const updateStatus = async (newStatus: FieldStatus) => {
    setLoading(true);
    try {
      const res = await fetch(
        `/api/v1/tenders/${tenderId}/fields/${fieldKey}/status`,
        {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${localStorage.getItem("access_token") ?? ""}`,
          },
          body: JSON.stringify({ status: newStatus }),
        }
      );
      if (res.ok) {
        onStatusChange(fieldKey, newStatus);
      } else {
        const err = await res.json();
        console.error("Status update failed:", err.detail);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex gap-1 mt-2 flex-wrap">
      {validNext.includes("VERIFIED") && (
        <StatusButton
          label="✓ Verify"
          onClick={() => updateStatus("VERIFIED")}
          disabled={loading}
          className="bg-green-100 text-green-700 hover:bg-green-200 border-green-300"
        />
      )}
      {validNext.includes("FLAGGED") && (
        <StatusButton
          label="⚑ Flag"
          onClick={() => updateStatus("FLAGGED")}
          disabled={loading}
          className="bg-red-100 text-red-700 hover:bg-red-200 border-red-300"
        />
      )}
      {validNext.includes("NEEDS_REVIEW") && (
        <StatusButton
          label="↩ Needs Review"
          onClick={() => updateStatus("NEEDS_REVIEW")}
          disabled={loading}
          className="bg-amber-100 text-amber-700 hover:bg-amber-200 border-amber-300"
        />
      )}
    </div>
  );
}

function StatusButton({
  label,
  onClick,
  disabled,
  className,
}: {
  label: string;
  onClick: () => void;
  disabled: boolean;
  className: string;
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`text-xs px-2 py-1 rounded border font-medium
                  transition-colors disabled:opacity-50 ${className}`}
    >
      {label}
    </button>
  );
}


// ─── Field Card ───────────────────────────────────────────────────────────────
// Use this to render each field in the validation workspace right panel

interface FieldCardProps {
  tenderId: string;
  fieldKey: string;
  fieldLabel: string;
  aiValue: string;
  humanValue?: string;
  confidenceScore: number;
  sourceText?: string;
  sourcePage?: number;
  status: FieldStatus;
  userRole: string;
  onStatusChange: (key: string, status: FieldStatus) => void;
  onSourceClick: (page: number) => void;
}

export function FieldCard({
  tenderId,
  fieldKey,
  fieldLabel,
  aiValue,
  humanValue,
  confidenceScore,
  sourceText,
  sourcePage,
  status,
  userRole,
  onStatusChange,
  onSourceClick,
}: FieldCardProps) {
  const [editing, setEditing] = useState(false);
  const [editValue, setEditValue] = useState(humanValue ?? aiValue ?? "");
  const [saving, setSaving] = useState(false);

  const displayValue = humanValue || aiValue || "Not found in document";
  const borderClass  = STATUS_STYLE[status] ?? "border-gray-200 bg-white";

  const confidenceBadgeClass = () => {
    if (status === "NOT_FOUND") return "bg-gray-100 text-gray-500";
    if (confidenceScore >= 85)  return "bg-green-100 text-green-700";
    if (confidenceScore >= 70)  return "bg-amber-100 text-amber-700";
    return "bg-red-100 text-red-700";
  };

  const saveEdit = async () => {
    setSaving(true);
    try {
      await fetch(`/api/v1/tenders/${tenderId}/fields/${fieldKey}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("access_token") ?? ""}`,
        },
        body: JSON.stringify({ value: editValue }),
      });
      setEditing(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={`rounded-lg border-2 p-3 mb-2 transition-all ${borderClass}`}>
      {/* Header row: label + confidence badge */}
      <div className="flex justify-between items-start mb-1">
        <span className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
          {fieldLabel}
        </span>
        <span className={`text-xs font-semibold px-1.5 py-0.5 rounded ${confidenceBadgeClass()}`}>
          {status === "NOT_FOUND" ? "Not Found" : `${confidenceScore}%`}
        </span>
      </div>

      {/* Value or edit input */}
      {editing ? (
        <div className="mt-1">
          <textarea
            value={editValue}
            onChange={(e) => setEditValue(e.target.value)}
            rows={3}
            className="w-full text-sm border border-gray-300 rounded p-1.5
                       resize-none focus:outline-none focus:ring-2 focus:ring-blue-400"
          />
          <div className="flex gap-2 mt-1">
            <button
              onClick={saveEdit}
              disabled={saving}
              className="text-xs px-2 py-1 bg-blue-600 text-white rounded
                         hover:bg-blue-700 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save"}
            </button>
            <button
              onClick={() => setEditing(false)}
              className="text-xs px-2 py-1 bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <div className="flex justify-between items-start mt-1">
          <p className="text-sm text-gray-800 flex-1 pr-2 leading-relaxed">
            {displayValue}
          </p>
          {userRole !== "viewer" && (
            <button
              onClick={() => setEditing(true)}
              className="text-xs text-blue-600 hover:text-blue-800 underline whitespace-nowrap flex-shrink-0"
            >
              Edit
            </button>
          )}
        </div>
      )}

      {/* Show original AI value if human has corrected it */}
      {humanValue && aiValue && humanValue !== aiValue && !editing && (
        <p className="text-xs text-gray-400 mt-1">
          AI: <span className="line-through">{aiValue}</span>
        </p>
      )}

      {/* Source citation — clickable */}
      {sourcePage && (
        <button
          onClick={() => onSourceClick(sourcePage)}
          className="text-xs text-blue-500 hover:text-blue-700 mt-1.5 block text-left"
        >
          📄 Source: Page {sourcePage}
        </button>
      )}

      {/* Status action buttons */}
      <FieldStatusButtons
        tenderId={tenderId}
        fieldKey={fieldKey}
        currentStatus={status}
        userRole={userRole}
        onStatusChange={onStatusChange}
      />
    </div>
  );
}
```

---

## File: frontend/components/ApprovalWorkflow.tsx

```tsx
"use client";

import { useState } from "react";

interface ApprovalWorkflowProps {
  tenderId: string;
  tenderStatus: string;
  userRole: string;
  readyForSubmission: boolean;
  blockingFields: string[];
  rejectionNote?: string | null;
  onActionComplete: () => void;
}

export function ApprovalWorkflow({
  tenderId,
  tenderStatus,
  userRole,
  readyForSubmission,
  blockingFields,
  rejectionNote,
  onActionComplete,
}: ApprovalWorkflowProps) {
  const [loading, setLoading]                   = useState(false);
  const [error, setError]                       = useState("");
  const [showRejectModal, setShowRejectModal]   = useState(false);
  const [showBlockingModal, setShowBlockingModal] = useState(false);
  const [rejectNote, setRejectNote]             = useState("");

  const isReviewer  = ["reviewer", "manager", "admin"].includes(userRole);
  const isManager   = ["manager", "admin"].includes(userRole);

  const post = async (path: string, body?: object) => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`/api/v1/tenders/${tenderId}/${path}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("access_token") ?? ""}`,
        },
        body: body ? JSON.stringify(body) : undefined,
      });
      const data = await res.json();
      if (!res.ok) {
        const msg =
          typeof data.detail === "object"
            ? data.detail.error
            : data.detail ?? "Request failed";
        throw new Error(msg);
      }
      onActionComplete();
      return data;
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = () => {
    if (!readyForSubmission) {
      setShowBlockingModal(true);
      return;
    }
    post("submit-for-approval");
  };

  const handleApprove = () => post("approve");

  const handleReject = async () => {
    if (!rejectNote.trim()) {
      setError("Rejection note cannot be empty");
      return;
    }
    await post("reject", { rejection_note: rejectNote });
    if (!error) setShowRejectModal(false);
  };

  return (
    <div className="w-full space-y-3">

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-sm
                        px-3 py-2 rounded-lg">
          {error}
        </div>
      )}

      {/* REVIEWER: rejection note from manager */}
      {tenderStatus === "NEEDS_REVISION" && rejectionNote && (
        <div className="bg-amber-50 border border-amber-300 rounded-lg p-3">
          <p className="text-sm font-semibold text-amber-800 mb-1">
            ↩ Returned for revision
          </p>
          <p className="text-sm text-amber-700">{rejectionNote}</p>
          <p className="text-xs text-amber-500 mt-1">
            Fix the flagged fields and re-submit.
          </p>
        </div>
      )}

      {/* REVIEWER: submit for approval button */}
      {isReviewer &&
        ["EXTRACTION_COMPLETE", "VERIFIED", "NEEDS_REVISION"].includes(tenderStatus) && (
          <div>
            <button
              onClick={handleSubmit}
              disabled={loading}
              title={
                !readyForSubmission
                  ? `Blocked by: ${blockingFields.join(", ")}`
                  : "Submit for manager approval"
              }
              className={`w-full py-2.5 px-4 rounded-lg text-sm font-semibold
                          transition-colors
                ${readyForSubmission
                  ? "bg-blue-600 text-white hover:bg-blue-700"
                  : "bg-gray-200 text-gray-400 cursor-not-allowed"}`}
            >
              {loading ? "Submitting..." : "Submit for Approval"}
            </button>
            {!readyForSubmission && blockingFields.length > 0 && (
              <p className="text-xs text-gray-500 mt-1 text-center">
                {blockingFields.length} field(s) still need review —{" "}
                <button
                  onClick={() => setShowBlockingModal(true)}
                  className="text-blue-500 underline"
                >
                  view list
                </button>
              </p>
            )}
          </div>
        )}

      {/* PENDING: status banner (visible to all non-viewers) */}
      {tenderStatus === "PENDING_APPROVAL" && userRole !== "viewer" && (
        <div className="bg-amber-50 border border-amber-300 rounded-lg p-3">
          <p className="text-sm font-semibold text-amber-800">
            ⏳ Awaiting manager approval
          </p>
        </div>
      )}

      {/* MANAGER: approve + reject buttons */}
      {isManager && tenderStatus === "PENDING_APPROVAL" && (
        <div className="flex gap-2">
          <button
            onClick={handleApprove}
            disabled={loading}
            className="flex-1 py-2.5 bg-green-600 text-white rounded-lg text-sm
                       font-semibold hover:bg-green-700 disabled:opacity-50
                       transition-colors"
          >
            ✓ Approve
          </button>
          <button
            onClick={() => { setShowRejectModal(true); setError(""); }}
            disabled={loading}
            className="flex-1 py-2.5 bg-red-100 text-red-700 rounded-lg text-sm
                       font-semibold hover:bg-red-200 border border-red-300
                       disabled:opacity-50 transition-colors"
          >
            ✗ Reject
          </button>
        </div>
      )}

      {/* APPROVED: success banner */}
      {tenderStatus === "APPROVED" && (
        <div className="bg-green-50 border border-green-300 rounded-lg p-3">
          <p className="text-sm font-semibold text-green-800">
            ✅ Approved — export is now available
          </p>
        </div>
      )}

      {/* ── Reject modal ── */}
      {showRejectModal && (
        <div className="fixed inset-0 bg-black bg-opacity-40 flex items-center
                        justify-center z-50 p-4">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-md p-6">
            <h3 className="text-base font-semibold text-gray-900 mb-3">
              Reject tender — add a note for the reviewer
            </h3>
            <textarea
              value={rejectNote}
              onChange={(e) => setRejectNote(e.target.value)}
              placeholder="Explain what needs to be corrected..."
              rows={4}
              className="w-full border border-gray-300 rounded-lg p-3 text-sm
                         resize-none focus:outline-none focus:ring-2 focus:ring-red-400"
            />
            {error && (
              <p className="text-xs text-red-600 mt-1">{error}</p>
            )}
            <div className="flex gap-2 mt-4">
              <button
                onClick={handleReject}
                disabled={loading}
                className="flex-1 py-2 bg-red-600 text-white rounded-lg text-sm
                           font-semibold hover:bg-red-700 disabled:opacity-50"
              >
                {loading ? "Sending..." : "Reject & notify reviewer"}
              </button>
              <button
                onClick={() => { setShowRejectModal(false); setError(""); }}
                disabled={loading}
                className="flex-1 py-2 bg-gray-100 text-gray-700 rounded-lg
                           text-sm font-semibold hover:bg-gray-200"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── Blocking fields modal ── */}
      {showBlockingModal && (
        <div className="fixed inset-0 bg-black bg-opacity-40 flex items-center
                        justify-center z-50 p-4">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-md p-6">
            <h3 className="text-base font-semibold text-gray-900 mb-2">
              Cannot submit yet
            </h3>
            <p className="text-sm text-gray-600 mb-3">
              These fields still need to be verified before submission:
            </p>
            <ul className="list-disc list-inside text-sm text-red-700 space-y-1 mb-4 max-h-48 overflow-y-auto">
              {blockingFields.map((f) => (
                <li key={f} className="font-mono">{f}</li>
              ))}
            </ul>
            <button
              onClick={() => setShowBlockingModal(false)}
              className="w-full py-2 bg-gray-100 text-gray-700 rounded-lg
                         text-sm font-semibold hover:bg-gray-200"
            >
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
```

---

## File: frontend/components/BulkVerifyButton.tsx

```tsx
"use client";

import { useState } from "react";
import { FieldStatus } from "./FieldStatusButtons";

interface Field {
  field_key: string;
  status: FieldStatus;
  confidence_score: number;
}

interface BulkVerifyButtonProps {
  tenderId: string;
  fields: Field[];
  onComplete: () => void;
}

export function BulkVerifyButton({
  tenderId,
  fields,
  onComplete,
}: BulkVerifyButtonProps) {
  const [loading, setLoading] = useState(false);
  const [result, setResult]   = useState<string>("");

  // Fields eligible for bulk verify
  const eligible = fields.filter(
    (f) =>
      f.confidence_score >= 85 &&
      ["AI_EXTRACTED", "NEEDS_REVIEW"].includes(f.status)
  );

  const handleBulkVerify = async () => {
    if (eligible.length === 0) return;
    setLoading(true);
    setResult("");
    try {
      const res = await fetch(
        `/api/v1/tenders/${tenderId}/fields/bulk-verify`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${localStorage.getItem("access_token") ?? ""}`,
          },
          body: JSON.stringify({
            field_keys: eligible.map((f) => f.field_key),
          }),
        }
      );
      if (res.ok) {
        const data = await res.json();
        setResult(
          `${data.verified} verified, ${data.skipped} skipped (low confidence)`
        );
        onComplete();
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="px-4 py-2 border-b border-gray-100 bg-gray-50">
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-500">
          {eligible.length} field(s) eligible for bulk verify (confidence ≥ 85%)
        </span>
        <button
          onClick={handleBulkVerify}
          disabled={eligible.length === 0 || loading}
          className="text-xs px-3 py-1.5 bg-blue-600 text-white rounded-lg
                     hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed
                     font-semibold transition-colors"
        >
          {loading ? "Verifying..." : `Verify All (${eligible.length})`}
        </button>
      </div>
      {result && (
        <p className="text-xs text-green-700 mt-1">{result}</p>
      )}
    </div>
  );
}
```

---

## Sprint 6 Acceptance Criteria Checklist

Run through every item below before calling Sprint 6 done.

```
API tests — run these with curl or Postman:

AC-01: Valid transition accepted
  PUT /api/v1/tenders/{id}/fields/nit_number/status
  Body: { "status": "VERIFIED" }
  Field current status: AI_EXTRACTED
  Expected: 200 { "success": true }

AC-02: Invalid transition rejected
  PUT /api/v1/tenders/{id}/fields/nit_number/status
  Body: { "status": "NEEDS_REVIEW" }
  Field current status: VERIFIED
  Expected: 400 with message about invalid transition

AC-03: Bulk verify only touches high confidence fields
  POST /api/v1/tenders/{id}/fields/bulk-verify
  Body: { "field_keys": ["field_a", "field_b", "field_c"] }
  field_a: confidence=90, field_b: confidence=60, field_c: confidence=85
  Expected: { "verified": 2, "skipped": 1, "skipped_keys": ["field_b"] }

AC-04: Progress endpoint counts correctly
  GET /api/v1/tenders/{id}/fields/progress
  Expected: counts match actual DB state for each status

AC-05: Submit blocked when fields unverified
  POST /api/v1/tenders/{id}/submit-for-approval
  When any field has status AI_EXTRACTED or NEEDS_REVIEW
  Expected: 400 { "error": "...", "blocking_fields": [...] }

AC-06: Submit succeeds when all fields verified
  POST /api/v1/tenders/{id}/submit-for-approval
  When all fields are VERIFIED or NOT_FOUND
  Expected: 200, tender status becomes PENDING_APPROVAL

AC-07: Approve requires manager role
  POST /api/v1/tenders/{id}/approve
  As reviewer role
  Expected: 403

AC-08: Approve works for manager
  POST /api/v1/tenders/{id}/approve
  As manager, tender is PENDING_APPROVAL
  Expected: 200, tender status becomes APPROVED

AC-09: Reject requires non-empty note
  POST /api/v1/tenders/{id}/reject
  Body: { "rejection_note": "" }
  Expected: 400

AC-10: Reject with note works
  POST /api/v1/tenders/{id}/reject
  Body: { "rejection_note": "Please fix the EMD amount" }
  Expected: 200, tender status becomes NEEDS_REVISION

AC-11: All actions write to audit_log
  After each of the above — query audit_log table
  SELECT * FROM audit_log WHERE tender_id = '{id}' ORDER BY timestamp DESC
  Expected: each action has a row with correct user_id, action, values

UI checks — verify in browser:

AC-12: Progress bar renders with correct coloured segments
AC-13: Field cards show correct border colour per status
AC-14: Verify/Flag/Needs Review buttons appear only for valid transitions
AC-15: Bulk verify button shows correct eligible count
AC-16: Submit button disabled when ready_for_submission = false
AC-17: Submit button shows blocking fields list on click when disabled
AC-18: Manager sees Approve/Reject buttons on PENDING_APPROVAL tender
AC-19: Reviewer sees rejection note banner on NEEDS_REVISION tender
AC-20: Viewer sees no edit or status buttons anywhere
```

---

*Sprint 6 complete. Proceed to Sprint 7 once all 20 AC pass.*
