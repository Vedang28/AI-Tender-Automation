"""
Pydantic v2 schemas — request/response models for all API endpoints.
"""
import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, ConfigDict

from app.models.models import UserRole, TenderStatus, FieldStatus


# ── USERS ─────────────────────────────────────────────────────────────
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:         uuid.UUID
    email:      str
    name:       str
    role:       UserRole
    is_active:  bool
    created_at: datetime


# ── TENDERS ───────────────────────────────────────────────────────────
class TenderCreate(BaseModel):
    tender_name: Optional[str] = None


class TenderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:          uuid.UUID
    nit_number:  Optional[str]
    title:       Optional[str]
    client_name: Optional[str]
    status:      TenderStatus
    created_at:  datetime
    updated_at:  datetime
    uploader:    Optional[UserOut] = None


class TenderListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:          uuid.UUID
    nit_number:  Optional[str]
    title:       Optional[str]
    client_name: Optional[str]
    status:      TenderStatus
    created_at:  datetime
    updated_at:  datetime


class TenderListResponse(BaseModel):
    items:  List[TenderListOut]
    total:  int
    page:   int
    limit:  int


# ── DOCUMENTS ─────────────────────────────────────────────────────────
class DocumentUploadResponse(BaseModel):
    tender_id:  uuid.UUID
    document_id: uuid.UUID
    status:     TenderStatus
    message:    str


class DocumentStatusResponse(BaseModel):
    tender_id:         uuid.UUID
    status:            TenderStatus
    page_count:        Optional[int]
    processing_status: Optional[str]
    updated_at:        datetime


# ── EXTRACTED FIELDS ──────────────────────────────────────────────────
class ExtractedFieldOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:               uuid.UUID
    field_key:        str
    field_label:      Optional[str]
    ai_value:         Optional[str]
    human_value:      Optional[str]
    confidence_score: Optional[int]
    source_page:      Optional[int]
    source_text:      Optional[str]
    status:           FieldStatus
    reviewer_notes:   Optional[str]
    reviewed_at:      Optional[datetime]


class FieldUpdateRequest(BaseModel):
    human_value:    str
    reviewer_notes: Optional[str] = None
    status:         Optional[FieldStatus] = FieldStatus.VERIFIED


class FieldsResponse(BaseModel):
    tender_id: uuid.UUID
    fields:    List[ExtractedFieldOut]
    total:     int
    verified:  int


# ── AUDIT LOG ─────────────────────────────────────────────────────────
class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:         uuid.UUID
    action:     str
    field_key:  Optional[str]
    old_value:  Optional[str]
    new_value:  Optional[str]
    ip_address: Optional[str]
    timestamp:  datetime


# ── EXPORTS ───────────────────────────────────────────────────────────
class ExportRequest(BaseModel):
    """POST body for /tenders/{id}/export"""
    export_types: List[str]
    # Valid: "word_technical", "word_commercial", "excel",
    #        "pdf_technical", "pdf_commercial"


class ExportResponse(BaseModel):
    export_id:    uuid.UUID
    export_type:  str
    version:      int
    download_url: str
    file_name:    Optional[str] = None
    generated_at: datetime


class ExportListResponse(BaseModel):
    """GET /tenders/{id}/exports — version history"""
    items: List[ExportResponse]
    total: int


class ExportDownloadResponse(BaseModel):
    """GET /tenders/{id}/exports/{export_id}/download"""
    download_url: str
    file_name:    Optional[str] = None
    expires_in:   str = "2 hours"


# ── FIELD STATUS WORKFLOW (Sprint 6) ─────────────────────────────────
class FieldStatusUpdate(BaseModel):
    """PUT /tenders/{id}/fields/{key}/status"""
    status: FieldStatus


class BulkVerifyRequest(BaseModel):
    """POST /tenders/{id}/fields/bulk-verify"""
    field_keys: List[str]


class BulkVerifyResponse(BaseModel):
    verified_count: int
    skipped_count:  int
    skipped_keys:   List[str]


class FieldProgressResponse(BaseModel):
    """GET /tenders/{id}/fields/progress"""
    total:                int
    verified:             int
    needs_review:         int
    flagged:              int
    not_found:            int
    ai_extracted:         int
    approved:             int
    ready_for_submission: bool


# ── APPROVAL WORKFLOW (Sprint 6) ─────────────────────────────────────
class RejectRequest(BaseModel):
    """POST /tenders/{id}/reject"""
    rejection_note: str


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:             uuid.UUID
    tender_id:      uuid.UUID
    submitted_by:   uuid.UUID
    submitted_at:   datetime
    reviewed_by:    Optional[uuid.UUID] = None
    reviewed_at:    Optional[datetime] = None
    decision:       Optional[str] = None
    rejection_note: Optional[str] = None
    version:        int


class ApprovalStatusResponse(BaseModel):
    tender_id:      uuid.UUID
    tender_status:  TenderStatus
    approvals:      List[ApprovalOut]
