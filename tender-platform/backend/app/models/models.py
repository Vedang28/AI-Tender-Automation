"""
SQLAlchemy ORM Models — all 6 tables.
"""
import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    String, Text, Integer, BigInteger, Boolean, DateTime,
    ForeignKey, UniqueConstraint, Enum as SAEnum, func
)
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

import enum


class UserRole(str, enum.Enum):
    admin    = "admin"
    manager  = "manager"
    reviewer = "reviewer"
    viewer   = "viewer"


class TenderStatus(str, enum.Enum):
    UPLOADED             = "UPLOADED"
    OCR_IN_PROGRESS      = "OCR_IN_PROGRESS"
    OCR_COMPLETE         = "OCR_COMPLETE"
    EXTRACTING           = "EXTRACTING"
    EXTRACTION_COMPLETE  = "EXTRACTION_COMPLETE"
    NEEDS_REVIEW         = "NEEDS_REVIEW"
    VERIFIED             = "VERIFIED"
    PENDING_APPROVAL     = "PENDING_APPROVAL"
    NEEDS_REVISION       = "NEEDS_REVISION"
    APPROVED             = "APPROVED"
    EXPORTED             = "EXPORTED"
    FAILED               = "FAILED"


class FieldStatus(str, enum.Enum):
    AI_EXTRACTED       = "AI_EXTRACTED"
    NEEDS_REVIEW       = "NEEDS_REVIEW"
    VERIFIED           = "VERIFIED"
    FLAGGED            = "FLAGGED"
    NOT_FOUND          = "NOT_FOUND"
    EXTRACTION_FAILED  = "EXTRACTION_FAILED"
    APPROVED           = "APPROVED"
    REJECTED           = "REJECTED"


class User(Base):
    __tablename__ = "users"

    id:          Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    keycloak_id: Mapped[str]       = mapped_column(String(255), unique=True, nullable=False)
    email:       Mapped[str]       = mapped_column(String(255), unique=True, nullable=False)
    name:        Mapped[str]       = mapped_column(String(255), nullable=False)
    role:        Mapped[UserRole]  = mapped_column(SAEnum(UserRole, name="user_role"), nullable=False, default=UserRole.reviewer)
    is_active:   Mapped[bool]      = mapped_column(Boolean, default=True)


# --- Approval model for Sprint 6 ---
import uuid as uuid_lib
from sqlalchemy import Column, String, Integer, Text, ForeignKey, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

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
    created_at:  Mapped[datetime]  = mapped_column(DateTime(timezone=True), server_default=func.now())

    tenders:    Mapped[List["Tender"]]   = relationship("Tender", back_populates="uploader")
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="user")


class Tender(Base):
    __tablename__ = "tenders"

    id:          Mapped[uuid.UUID]       = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nit_number:  Mapped[Optional[str]]   = mapped_column(String(255), unique=True, nullable=True)
    title:       Mapped[Optional[str]]   = mapped_column(String(500), nullable=True)
    client_name: Mapped[Optional[str]]   = mapped_column(String(500), nullable=True)
    uploaded_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    status:      Mapped[TenderStatus]    = mapped_column(SAEnum(TenderStatus, name="tender_status"), default=TenderStatus.UPLOADED)
    created_at:  Mapped[datetime]        = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at:  Mapped[datetime]        = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    uploader:   Mapped[Optional["User"]]               = relationship("User", back_populates="tenders")
    documents:  Mapped[List["TenderDocument"]]         = relationship("TenderDocument", back_populates="tender", cascade="all, delete-orphan")
    fields:     Mapped[List["ExtractedField"]]         = relationship("ExtractedField", back_populates="tender", cascade="all, delete-orphan")
    audit_logs: Mapped[List["AuditLog"]]               = relationship("AuditLog", back_populates="tender")
    exports:    Mapped[List["Export"]]                 = relationship("Export", back_populates="tender")
    approvals:  Mapped[List["Approval"]]              = relationship("Approval", back_populates="tender", order_by="Approval.submitted_at.desc()")


class TenderDocument(Base):
    __tablename__ = "tender_documents"

    id:                Mapped[uuid.UUID]       = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tender_id:         Mapped[uuid.UUID]       = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False)
    file_name:         Mapped[str]             = mapped_column(String(500), nullable=False)
    storage_path:      Mapped[str]             = mapped_column(String(1000), nullable=False)
    mime_type:         Mapped[Optional[str]]   = mapped_column(String(100), nullable=True)
    page_count:        Mapped[Optional[int]]   = mapped_column(Integer, nullable=True)
    file_size_bytes:   Mapped[Optional[int]]   = mapped_column(BigInteger, nullable=True)
    processing_status: Mapped[str]             = mapped_column(String(100), default="PENDING")
    ocr_completed_at:  Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:        Mapped[datetime]        = mapped_column(DateTime(timezone=True), server_default=func.now())

    tender: Mapped["Tender"] = relationship("Tender", back_populates="documents")


class ExtractedField(Base):
    __tablename__ = "extracted_fields"
    __table_args__ = (UniqueConstraint("tender_id", "field_key", name="uq_tender_field"),)

    id:               Mapped[uuid.UUID]       = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tender_id:        Mapped[uuid.UUID]       = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False)
    field_key:        Mapped[str]             = mapped_column(String(100), nullable=False)
    field_label:      Mapped[Optional[str]]   = mapped_column(String(255), nullable=True)
    ai_value:         Mapped[Optional[str]]   = mapped_column(Text, nullable=True)
    human_value:      Mapped[Optional[str]]   = mapped_column(Text, nullable=True)
    confidence_score: Mapped[Optional[int]]   = mapped_column(Integer, nullable=True)
    source_page:      Mapped[Optional[int]]   = mapped_column(Integer, nullable=True)
    source_text:      Mapped[Optional[str]]   = mapped_column(Text, nullable=True)
    status:           Mapped[FieldStatus]     = mapped_column(SAEnum(FieldStatus, name="field_status"), default=FieldStatus.AI_EXTRACTED)
    reviewer_notes:   Mapped[Optional[str]]   = mapped_column(Text, nullable=True)
    reviewed_by:      Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at:      Mapped[Optional[datetime]]  = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:       Mapped[datetime]        = mapped_column(DateTime(timezone=True), server_default=func.now())

    tender:   Mapped["Tender"] = relationship("Tender", back_populates="fields")
    reviewer: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by])


class AuditLog(Base):
    """APPEND-ONLY. Never UPDATE or DELETE rows from this table."""
    __tablename__ = "audit_log"

    id:         Mapped[uuid.UUID]       = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tender_id:  Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id"), nullable=True)
    user_id:    Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    action:     Mapped[str]             = mapped_column(String(100), nullable=False)
    field_key:  Mapped[Optional[str]]   = mapped_column(String(100), nullable=True)
    old_value:  Mapped[Optional[str]]   = mapped_column(Text, nullable=True)
    new_value:  Mapped[Optional[str]]   = mapped_column(Text, nullable=True)
    ip_address: Mapped[Optional[str]]   = mapped_column(INET, nullable=True)
    user_agent: Mapped[Optional[str]]   = mapped_column(Text, nullable=True)
    timestamp:  Mapped[datetime]        = mapped_column(DateTime(timezone=True), server_default=func.now())

    tender: Mapped[Optional["Tender"]] = relationship("Tender", back_populates="audit_logs")
    user:   Mapped[Optional["User"]]   = relationship("User", back_populates="audit_logs")


class Export(Base):
    __tablename__ = "exports"

    id:           Mapped[uuid.UUID]       = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tender_id:    Mapped[uuid.UUID]       = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id"), nullable=False)
    export_type:  Mapped[Optional[str]]   = mapped_column(String(50), nullable=True)
    file_name:    Mapped[Optional[str]]   = mapped_column(String(500), nullable=True)
    version:      Mapped[int]             = mapped_column(Integer, default=1)
    storage_path: Mapped[Optional[str]]   = mapped_column(String(1000), nullable=True)
    generated_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    generated_at: Mapped[datetime]        = mapped_column(DateTime(timezone=True), server_default=func.now())

    tender: Mapped["Tender"] = relationship("Tender", back_populates="exports")


class Approval(Base):
    __tablename__ = "approvals"

    id:             Mapped[uuid.UUID]              = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tender_id:      Mapped[uuid.UUID]              = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False)
    submitted_by:   Mapped[uuid.UUID]              = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    submitted_at:   Mapped[datetime]               = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_by:    Mapped[Optional[uuid.UUID]]    = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at:    Mapped[Optional[datetime]]     = mapped_column(DateTime(timezone=True), nullable=True)
    decision:       Mapped[Optional[str]]          = mapped_column(String(20), nullable=True)
    rejection_note: Mapped[Optional[str]]          = mapped_column(Text, nullable=True)
    version:        Mapped[int]                    = mapped_column(Integer, nullable=False, server_default="1")

    tender:    Mapped["Tender"]         = relationship("Tender", back_populates="approvals")
    submitter: Mapped["User"]           = relationship("User", foreign_keys=[submitted_by])
    reviewer:  Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by])
