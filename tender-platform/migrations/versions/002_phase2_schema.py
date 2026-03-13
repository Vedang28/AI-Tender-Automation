"""Phase 2 schema additions

Revision ID: 002
Revises: 001
Create Date: 2026-03-13
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Extend ENUMs with Phase 2 values ──────────────────────────────
    # TenderStatus: add PENDING_APPROVAL, NEEDS_REVISION, EXPORTED
    op.execute("ALTER TYPE tender_status ADD VALUE IF NOT EXISTS 'PENDING_APPROVAL'")
    op.execute("ALTER TYPE tender_status ADD VALUE IF NOT EXISTS 'NEEDS_REVISION'")
    op.execute("ALTER TYPE tender_status ADD VALUE IF NOT EXISTS 'EXPORTED'")

    # FieldStatus: add APPROVED, REJECTED
    op.execute("ALTER TYPE field_status ADD VALUE IF NOT EXISTS 'APPROVED'")
    op.execute("ALTER TYPE field_status ADD VALUE IF NOT EXISTS 'REJECTED'")

    # ── Add file_name + export_format + approval_id to exports ────────
    op.add_column('exports', sa.Column('file_name', sa.String(500), nullable=True))
    op.add_column('exports', sa.Column('export_format', sa.String(20), nullable=True))
    op.add_column('exports', sa.Column('approval_id', postgresql.UUID(as_uuid=True),
                                        sa.ForeignKey('approvals.id'), nullable=True))

    # ── Approvals table ───────────────────────────────────────────────
    op.create_table(
        'approvals',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tender_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('tenders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('submitted_by', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id'), nullable=False),
        sa.Column('submitted_at', sa.TIMESTAMP(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('reviewed_by', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id'), nullable=True),
        sa.Column('reviewed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('decision', sa.String(20), nullable=True),
        sa.Column('rejection_note', sa.Text(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
    )

    # ── Notifications table ───────────────────────────────────────────
    op.create_table(
        'notifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tender_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('tenders.id'), nullable=True),
        sa.Column('recipient_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id'), nullable=True),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('type', sa.String(100), nullable=False),
        sa.Column('subject', sa.String(500), nullable=True),
        sa.Column('sent_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='PENDING'),
        sa.Column('error_msg', sa.Text(), nullable=True),
    )

    # ── Add columns to tenders for repository filtering ───────────────
    op.add_column('tenders', sa.Column('state', sa.String(100), nullable=True))
    op.add_column('tenders', sa.Column('project_type', sa.String(100), nullable=True))
    op.add_column('tenders', sa.Column('voltage_level', sa.String(50), nullable=True))
    op.add_column('tenders', sa.Column('estimated_cost_value', sa.Numeric(), nullable=True))

    # ── Full-text search vector on tenders ────────────────────────────
    op.execute("ALTER TABLE tenders ADD COLUMN IF NOT EXISTS search_vector tsvector")
    op.execute("CREATE INDEX IF NOT EXISTS tenders_search_idx ON tenders USING GIN(search_vector)")

    # Auto-update search vector trigger
    op.execute("""
        CREATE OR REPLACE FUNCTION update_tender_search_vector()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.search_vector =
                setweight(to_tsvector('english', COALESCE(NEW.nit_number, '')), 'A') ||
                setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
                setweight(to_tsvector('english', COALESCE(NEW.client_name, '')), 'B');
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        DROP TRIGGER IF EXISTS tenders_search_update ON tenders;
        CREATE TRIGGER tenders_search_update
            BEFORE INSERT OR UPDATE ON tenders
            FOR EACH ROW EXECUTE FUNCTION update_tender_search_vector();
    """)

    # ── Full-text search on extracted_fields ──────────────────────────
    op.execute("ALTER TABLE extracted_fields ADD COLUMN IF NOT EXISTS search_vector tsvector")
    op.execute("CREATE INDEX IF NOT EXISTS fields_search_idx ON extracted_fields USING GIN(search_vector)")

    # ── Repository filtering indexes ──────────────────────────────────
    op.create_index('idx_tenders_state', 'tenders', ['state'])
    op.create_index('idx_tenders_project_type', 'tenders', ['project_type'])
    op.create_index('idx_tenders_client_name', 'tenders', ['client_name'])
    op.create_index('idx_tenders_created_at', 'tenders', ['created_at'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_tenders_created_at', table_name='tenders')
    op.drop_index('idx_tenders_client_name', table_name='tenders')
    op.drop_index('idx_tenders_project_type', table_name='tenders')
    op.drop_index('idx_tenders_state', table_name='tenders')

    # Drop triggers and functions
    op.execute("DROP TRIGGER IF EXISTS tenders_search_update ON tenders")
    op.execute("DROP FUNCTION IF EXISTS update_tender_search_vector()")

    # Drop search vectors
    op.execute("ALTER TABLE extracted_fields DROP COLUMN IF EXISTS search_vector")
    op.execute("ALTER TABLE tenders DROP COLUMN IF EXISTS search_vector")

    # Drop new tenders columns
    op.drop_column('tenders', 'estimated_cost_value')
    op.drop_column('tenders', 'voltage_level')
    op.drop_column('tenders', 'project_type')
    op.drop_column('tenders', 'state')

    # Drop tables
    op.drop_table('notifications')
    op.drop_table('approvals')

    # Drop export columns
    op.drop_column('exports', 'approval_id')
    op.drop_column('exports', 'export_format')
    op.drop_column('exports', 'file_name')

    # NOTE: PostgreSQL does not support removing values from ENUMs.
    # The added enum values (PENDING_APPROVAL, NEEDS_REVISION, EXPORTED,
    # APPROVED, REJECTED) will remain. To fully remove them, drop and
    # recreate the types — which requires recreating dependent columns.
