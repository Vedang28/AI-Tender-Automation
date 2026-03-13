"""Initial schema

Revision ID: 001
Create Date: 2026-03-12
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── ENUMs ─────────────────────────────────────────────────────────
    op.execute("CREATE TYPE user_role AS ENUM ('admin','manager','reviewer','viewer')")
    op.execute("""
        CREATE TYPE tender_status AS ENUM (
            'UPLOADED','OCR_IN_PROGRESS','OCR_COMPLETE',
            'EXTRACTING','EXTRACTION_COMPLETE','NEEDS_REVIEW',
            'VERIFIED','APPROVED','FAILED'
        )
    """)
    op.execute("""
        CREATE TYPE field_status AS ENUM (
            'AI_EXTRACTED','NEEDS_REVIEW','VERIFIED','FLAGGED','NOT_FOUND','EXTRACTION_FAILED'
        )
    """)

    # ── USERS ─────────────────────────────────────────────────────────
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('keycloak_id', sa.String(255), unique=True, nullable=False),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('role', postgresql.ENUM('admin','manager','reviewer','viewer',
                                          name='user_role', create_type=False),
                  nullable=False, server_default='reviewer'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
    )

    # ── TENDERS ───────────────────────────────────────────────────────
    op.create_table(
        'tenders',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('nit_number', sa.String(255), unique=True, nullable=True),
        sa.Column('title', sa.String(500), nullable=True),
        sa.Column('client_name', sa.String(500), nullable=True),
        sa.Column('uploaded_by', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id'), nullable=True),
        sa.Column('status', postgresql.ENUM(
            'UPLOADED','OCR_IN_PROGRESS','OCR_COMPLETE',
            'EXTRACTING','EXTRACTION_COMPLETE','NEEDS_REVIEW',
            'VERIFIED','APPROVED','FAILED',
            name='tender_status', create_type=False),
            nullable=False, server_default='UPLOADED'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
    )

    # ── TENDER_DOCUMENTS ──────────────────────────────────────────────
    op.create_table(
        'tender_documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tender_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('tenders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('file_name', sa.String(500), nullable=False),
        sa.Column('storage_path', sa.String(1000), nullable=False),
        sa.Column('mime_type', sa.String(100), nullable=True),
        sa.Column('page_count', sa.Integer(), nullable=True),
        sa.Column('file_size_bytes', sa.BigInteger(), nullable=True),
        sa.Column('processing_status', sa.String(100), server_default='PENDING'),
        sa.Column('ocr_completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
    )

    # ── EXTRACTED_FIELDS ──────────────────────────────────────────────
    op.create_table(
        'extracted_fields',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tender_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('tenders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('field_key', sa.String(100), nullable=False),
        sa.Column('field_label', sa.String(255), nullable=True),
        sa.Column('ai_value', sa.Text(), nullable=True),
        sa.Column('human_value', sa.Text(), nullable=True),
        sa.Column('confidence_score', sa.Integer(), nullable=True),
        sa.Column('source_page', sa.Integer(), nullable=True),
        sa.Column('source_text', sa.Text(), nullable=True),
        sa.Column('status', postgresql.ENUM(
            'AI_EXTRACTED','NEEDS_REVIEW','VERIFIED','FLAGGED','NOT_FOUND','EXTRACTION_FAILED',
            name='field_status', create_type=False),
            nullable=False, server_default='AI_EXTRACTED'),
        sa.Column('reviewer_notes', sa.Text(), nullable=True),
        sa.Column('reviewed_by', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id'), nullable=True),
        sa.Column('reviewed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.UniqueConstraint('tender_id', 'field_key', name='uq_tender_field'),
    )

    # ── AUDIT_LOG (APPEND-ONLY — never UPDATE/DELETE) ─────────────────
    op.create_table(
        'audit_log',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tender_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('tenders.id'), nullable=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id'), nullable=True),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('field_key', sa.String(100), nullable=True),
        sa.Column('old_value', sa.Text(), nullable=True),
        sa.Column('new_value', sa.Text(), nullable=True),
        sa.Column('ip_address', postgresql.INET(), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('timestamp', sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
    )

    # CRITICAL: Enforce append-only — revoke UPDATE and DELETE from all roles
    op.execute("REVOKE UPDATE, DELETE ON audit_log FROM PUBLIC")
    op.execute("REVOKE UPDATE, DELETE ON audit_log FROM tender_user")

    # ── EXPORTS ───────────────────────────────────────────────────────
    op.create_table(
        'exports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tender_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('tenders.id'), nullable=False),
        sa.Column('export_type', sa.String(50), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('storage_path', sa.String(1000), nullable=True),
        sa.Column('generated_by', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id'), nullable=True),
        sa.Column('generated_at', sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
    )

    # ── INDEXES ───────────────────────────────────────────────────────
    op.create_index('idx_tenders_status', 'tenders', ['status'])
    op.create_index('idx_tenders_uploaded_by', 'tenders', ['uploaded_by'])
    op.create_index('idx_extracted_fields_tender', 'extracted_fields', ['tender_id'])
    op.create_index('idx_extracted_fields_status', 'extracted_fields', ['status'])
    op.create_index('idx_audit_log_tender', 'audit_log', ['tender_id'])
    op.create_index('idx_audit_log_user', 'audit_log', ['user_id'])
    op.create_index('idx_audit_log_timestamp', 'audit_log', ['timestamp'])


def downgrade() -> None:
    op.drop_table('exports')
    op.drop_table('audit_log')
    op.drop_table('extracted_fields')
    op.drop_table('tender_documents')
    op.drop_table('tenders')
    op.drop_table('users')
    op.execute("DROP TYPE IF EXISTS field_status")
    op.execute("DROP TYPE IF EXISTS tender_status")
    op.execute("DROP TYPE IF EXISTS user_role")
