# Phase 2 Build Prompt
## AI-Enabled Tender Document Automation Platform
**Full Workflow Platform — Step-by-Step Build Instructions for Antigravity**

---

| Field | Detail |
|---|---|
| **Project** | AI Tender Automation Platform — Phase 2 |
| **Client** | ADQ Services — Engineering & Procurement Division |
| **Prepared For** | Antigravity Development Team |
| **Prerequisite** | Phase 1 must be complete and UAT-passed before starting Phase 2 |
| **Tech Constraint** | 100% Free / Open Source Stack |
| **Target** | End-to-end workflow: upload → validate → approve → download review docs |
| **Timeline** | 8 Weeks (5 Sprints) |
| **Version** | v1.0 — March 2026 |

> **This document is a complete, copy-paste-ready build prompt for Antigravity. Every section is a direct instruction. Follow the steps in order. Phase 2 builds directly on top of the Phase 1 codebase — do not start a new project.**

---

## Table of Contents

1. [Project Context & What Phase 2 Adds](#1-project-context--what-phase-2-adds)
2. [Free Tech Stack — Paid-to-Free Substitutions](#2-free-tech-stack--paid-to-free-substitutions)
3. [System Architecture Changes](#3-system-architecture-changes)
4. [Database Schema Additions](#4-database-schema-additions)
5. [Step-by-Step Build Instructions](#5-step-by-step-build-instructions)
6. [Acceptance Criteria](#6-acceptance-criteria)
7. [Environment Variables & Setup Checklist](#7-environment-variables--setup-checklist)
8. [Master Prompt for Antigravity](#8-master-prompt-for-antigravity)

---

## 1. Project Context & What Phase 2 Adds

### 1.1 Where We Are

Phase 1 delivered a working AI extraction engine. An ADQ reviewer can now:
- Upload a tender PDF
- Get 25 fields extracted with confidence scores and source citations in under 15 minutes
- Correct fields in a side-by-side validation workspace
- Export extracted fields to Excel

### 1.2 What Phase 2 Must Deliver

Phase 2 transforms the extraction engine into a **complete business workflow platform**. By the end of Phase 2, the entire manual tender review process is replaced end-to-end.

| # | Deliverable | Description |
|---|---|---|
| 1 | **Auto-Generated Review Documents** | Technical Review (.docx) and Commercial Review (.docx) auto-populated from ADQ's Word templates |
| 2 | **Enhanced Validation Workspace** | Field status workflow: AI Extracted → Needs Review → Verified → Approved |
| 3 | **Manager Approval Workflow** | Tender cannot be exported without all fields verified and Manager approved |
| 4 | **OneDrive / SharePoint Integration** | Import tender documents directly from Microsoft 365 — no manual download |
| 5 | **Tender Repository** | Searchable, filterable knowledge base of all processed tenders |
| 6 | **Bulk Upload** | Upload up to 10 tenders simultaneously via async queue |
| 7 | **Full RBAC** | Admin, Manager, Reviewer, Viewer roles enforced at API level |
| 8 | **Email Notifications** | Notify reviewers on extraction complete; managers on pending approval |
| 9 | **Admin Portal** | User management, re-trigger processing, system health view |

### 1.3 The Non-Negotiable Constraint — Free Stack Only

> **The original proposal specified paid Microsoft services for document generation, email delivery, and search. ALL of these are replaced with free, open-source equivalents. Do not introduce any paid API or service.**

---

## 2. Free Tech Stack — Paid-to-Free Substitutions

### 2.1 Paid-to-Free Substitution Map

| Original (PAID — DO NOT USE) | Free Replacement (USE THIS) | Why It Works |
|---|---|---|
| Azure OpenAI GPT-4o | Ollama + Llama 3.1 8B / Groq free tier | Already set up in Phase 1 |
| Azure text-embedding-3-small | nomic-embed-text via Ollama | Already set up in Phase 1 |
| Azure Document Intelligence | Tesseract + pdfplumber | Already set up in Phase 1 |
| Azure AI Search (vector + full-text) | ChromaDB + PostgreSQL full-text search | ChromaDB for vectors; PostgreSQL tsvector for full-text |
| Azure Blob Storage | MinIO self-hosted | Already set up in Phase 1 |
| Azure Service Bus | Redis Streams | Already set up in Phase 1 |
| Azure AD / Entra ID | Keycloak self-hosted | Already set up in Phase 1 |
| **Microsoft Graph API (OneDrive)** | **Nextcloud self-hosted OR direct upload fallback** | Nextcloud is free, self-hosted, open source; has file picker API |
| **python-docx (AGPL risk)** | **python-docx (MIT — use v1.x)** | v1.x is MIT licensed, safe for commercial use |
| **Azure Communication Services (email)** | **SMTP via Gmail free tier OR Mailhog (dev)** | Gmail SMTP: free 500/day; Mailhog: local dev email testing |
| **Azure Monitor** | **Prometheus + Grafana** | Already planned in Phase 1 |
| **ELK Stack (SSPL risk)** | **OpenSearch (Apache 2.0)** | Apache 2.0 fork of Elasticsearch, identical API |

### 2.2 Complete Free Stack — Phase 2 Full Picture

| Layer | Technology | Licence | Notes |
|---|---|---|---|
| Frontend | Next.js 14 + React 18 + TypeScript | MIT | From Phase 1 |
| Frontend | Tailwind CSS + shadcn/ui | MIT | From Phase 1 |
| Frontend | react-pdf (pdfjs-dist) | Apache 2.0 | From Phase 1 |
| Frontend | TanStack Query | MIT | From Phase 1 |
| Frontend | Nextcloud File Picker (JS SDK) | AGPL (client-side only) | For document import from Nextcloud |
| Backend | Python FastAPI + Pydantic v2 | MIT | From Phase 1 |
| Backend | SQLAlchemy + Alembic | MIT | From Phase 1 |
| Backend | python-jose | MIT | From Phase 1 |
| AI — LLM | Ollama + Llama 3.1 8B (local) | MIT / Meta Community | From Phase 1 |
| AI — LLM | Groq API free tier (fallback) | Free tier | From Phase 1 |
| AI — Embeddings | nomic-embed-text via Ollama | Apache 2.0 | From Phase 1 |
| AI — Orchestration | LangChain + LangGraph | MIT | From Phase 1 |
| OCR | Tesseract + pdfplumber | Apache 2.0 / MIT | From Phase 1 |
| Vector DB | ChromaDB | Apache 2.0 | From Phase 1 |
| Full-text Search | PostgreSQL tsvector + GIN index | PostgreSQL licence | Built into PostgreSQL — no extra service |
| Primary DB | PostgreSQL 15 | PostgreSQL licence | From Phase 1 |
| Cache + Queue | Redis 7.2 | BSD | From Phase 1 |
| File Storage | MinIO | Apache 2.0 | From Phase 1 |
| Auth | Keycloak | Apache 2.0 | From Phase 1 |
| **Document Generation** | **python-docx v1.x** | **MIT** | Generate .docx review documents from templates |
| **Document Generation** | **Jinja2** | **BSD** | Template engine for dynamic field population |
| **Excel Export** | **openpyxl** | **MIT** | Excel summary export |
| **PDF Export** | **WeasyPrint** | **BSD** | PDF export of review documents |
| **Email** | **aiosmtplib + Gmail SMTP** | **MIT / Free** | Async email via Gmail free SMTP (500/day) |
| **Email (dev)** | **Mailhog** | **MIT** | Local email testing — catches all outgoing emails |
| **File Import** | **Nextcloud self-hosted** | **AGPL** | Self-hosted file storage with web file picker |
| **Search** | **PostgreSQL tsvector** | **PostgreSQL** | Full-text search across tender repository |
| DevOps | Docker + Docker Compose | Apache 2.0 | From Phase 1 |
| DevOps | GitHub Actions | Free | From Phase 1 |
| Monitoring | Prometheus + Grafana | Apache 2.0 | From Phase 1 |
| Logging | OpenSearch + Grafana | Apache 2.0 | Replaces ELK Stack |

### 2.3 OneDrive Integration — Free Alternative Strategy

> The original proposal used Microsoft Graph API to import files from OneDrive and SharePoint. This requires an active Microsoft 365 subscription and Azure AD admin consent. For the free stack, we replace this with **Nextcloud** — a self-hosted, open-source file management platform with an identical file picker experience.

**Option A (Recommended): Nextcloud self-hosted**
- Deploy Nextcloud via Docker (Apache 2.0 licence)
- Users upload tenders to Nextcloud instead of OneDrive
- Platform uses Nextcloud's WebDAV API to import files
- Identical UX — user browses and selects files in a picker
- 100% free, no Microsoft subscription needed

**Option B: Direct upload (fallback)**
- If client insists on OneDrive: keep the drag-and-drop upload from Phase 1
- Users download from OneDrive manually and upload to the platform
- No integration needed — works today with Phase 1 code

**Option C: Rclone bridge (advanced)**
- Rclone (MIT licence) can mount OneDrive, Google Drive, SharePoint as a local folder
- Platform monitors a folder and auto-ingests new files
- Requires user to authenticate rclone separately — one-time setup

---

## 3. System Architecture Changes

### 3.1 New Services Added in Phase 2

```
tender-platform/
├── frontend/
│   ├── app/(app)/
│   │   ├── dashboard/page.tsx          # UPDATED: bulk upload, status dashboard
│   │   ├── tenders/[id]/page.tsx       # UPDATED: field status workflow, approval
│   │   ├── repository/page.tsx         # NEW: searchable tender repository
│   │   ├── admin/page.tsx              # NEW: admin portal
│   │   └── import/page.tsx             # NEW: Nextcloud file picker
│   └── components/
│       ├── ApprovalWorkflow.tsx         # NEW
│       ├── TenderRepository.tsx         # NEW
│       ├── BulkUploadQueue.tsx          # NEW
│       └── AdminPanel.tsx              # NEW
├── backend/
│   └── app/
│       ├── routers/
│       │   ├── exports.py              # UPDATED: Word + Excel + PDF export
│       │   ├── repository.py           # NEW: search + filter endpoints
│       │   ├── approvals.py            # NEW: manager approval workflow
│       │   ├── notifications.py        # NEW: email notification triggers
│       │   ├── admin.py                # NEW: admin management endpoints
│       │   └── nextcloud.py            # NEW: Nextcloud file import
│       └── services/
│           ├── export_service.py       # NEW: document generation logic
│           ├── email_service.py        # NEW: async email via SMTP
│           └── search_service.py       # NEW: PostgreSQL full-text search
├── ai/
│   └── workers/
│       └── bulk_worker.py              # NEW: handles multiple tender queue
├── templates/
│   ├── technical_review.docx           # ADQ's Word template (provided by client)
│   ├── commercial_review.docx          # ADQ's Word template (provided by client)
│   └── email/
│       ├── extraction_complete.html    # Email template
│       └── approval_required.html     # Email template
└── infra/
    ├── docker-compose.yml              # UPDATED: add Nextcloud, Mailhog, OpenSearch
    └── nextcloud/                      # NEW: Nextcloud config
```

### 3.2 Updated Docker Compose — New Services

Add these services to the existing `infra/docker-compose.yml` from Phase 1:

```yaml
# Add to existing docker-compose.yml

  nextcloud:
    image: nextcloud:28-apache
    environment:
      MYSQL_HOST: nextcloud-db
      MYSQL_DATABASE: nextcloud
      MYSQL_USER: nextcloud
      MYSQL_PASSWORD: nextcloud_pass
      NEXTCLOUD_ADMIN_USER: admin
      NEXTCLOUD_ADMIN_PASSWORD: admin123
    volumes:
      - nextcloud_data:/var/www/html
    ports:
      - '8090:80'
    depends_on:
      - nextcloud-db

  nextcloud-db:
    image: mariadb:10.11
    environment:
      MYSQL_ROOT_PASSWORD: root_pass
      MYSQL_DATABASE: nextcloud
      MYSQL_USER: nextcloud
      MYSQL_PASSWORD: nextcloud_pass
    volumes:
      - nextcloud_db_data:/var/lib/mysql

  mailhog:
    image: mailhog/mailhog:latest
    ports:
      - '1025:1025'   # SMTP port
      - '8025:8025'   # Web UI to view emails

  opensearch:
    image: opensearchproject/opensearch:2.13.0
    environment:
      - discovery.type=single-node
      - DISABLE_SECURITY_PLUGIN=true
      - OPENSEARCH_JAVA_OPTS=-Xms512m -Xmx512m
    volumes:
      - opensearch_data:/usr/share/opensearch/data
    ports:
      - '9200:9200'

volumes:
  nextcloud_data: {}
  nextcloud_db_data: {}
  opensearch_data: {}
```

---

## 4. Database Schema Additions

### 4.1 New Migration — Phase 2 Tables

Run as `migrations/versions/002_phase2_schema.py`:

```sql
-- Field status gets new values
ALTER TYPE field_status ADD VALUE 'APPROVED';
ALTER TYPE field_status ADD VALUE 'REJECTED';

-- Tender status gets new values
ALTER TYPE tender_status ADD VALUE 'PENDING_APPROVAL';
ALTER TYPE tender_status ADD VALUE 'NEEDS_REVISION';
ALTER TYPE tender_status ADD VALUE 'APPROVED';
ALTER TYPE tender_status ADD VALUE 'EXPORTED';

-- Approval records
CREATE TABLE approvals (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tender_id       UUID NOT NULL REFERENCES tenders(id) ON DELETE CASCADE,
  submitted_by    UUID NOT NULL REFERENCES users(id),
  submitted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  reviewed_by     UUID REFERENCES users(id),
  reviewed_at     TIMESTAMPTZ,
  decision        VARCHAR(20),       -- 'APPROVED' or 'REJECTED'
  rejection_note  TEXT,
  version         INTEGER NOT NULL DEFAULT 1
);

-- Exported documents (extend existing exports table)
ALTER TABLE exports ADD COLUMN export_format VARCHAR(20);
-- export_format: 'excel', 'word_technical', 'word_commercial', 'pdf_technical', 'pdf_commercial'
ALTER TABLE exports ADD COLUMN file_name VARCHAR(500);
ALTER TABLE exports ADD COLUMN approval_id UUID REFERENCES approvals(id);

-- Email notification log
CREATE TABLE notifications (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tender_id    UUID REFERENCES tenders(id),
  recipient_id UUID REFERENCES users(id),
  email        VARCHAR(255) NOT NULL,
  type         VARCHAR(100) NOT NULL,
  -- types: 'EXTRACTION_COMPLETE', 'APPROVAL_REQUIRED', 'APPROVED', 'REJECTED', 'PROCESSING_FAILED'
  subject      VARCHAR(500),
  sent_at      TIMESTAMPTZ,
  status       VARCHAR(20) DEFAULT 'PENDING',  -- PENDING, SENT, FAILED
  error_msg    TEXT
);

-- Full-text search index on tenders
ALTER TABLE tenders ADD COLUMN search_vector tsvector;

CREATE INDEX tenders_search_idx ON tenders USING GIN(search_vector);

-- Function to update search vector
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

CREATE TRIGGER tenders_search_update
  BEFORE INSERT OR UPDATE ON tenders
  FOR EACH ROW EXECUTE FUNCTION update_tender_search_vector();

-- Full-text search on extracted fields too
ALTER TABLE extracted_fields ADD COLUMN search_vector tsvector;
CREATE INDEX fields_search_idx ON extracted_fields USING GIN(search_vector);
```

### 4.2 Tender Repository Filters — Index These Columns

```sql
-- Add columns to tenders table for repository filtering
ALTER TABLE tenders ADD COLUMN state VARCHAR(100);
ALTER TABLE tenders ADD COLUMN project_type VARCHAR(100);
ALTER TABLE tenders ADD COLUMN voltage_level VARCHAR(50);
ALTER TABLE tenders ADD COLUMN estimated_cost_value NUMERIC;  -- parsed from extracted field

-- Indexes for fast filtering
CREATE INDEX idx_tenders_state ON tenders(state);
CREATE INDEX idx_tenders_project_type ON tenders(project_type);
CREATE INDEX idx_tenders_client_name ON tenders(client_name);
CREATE INDEX idx_tenders_status ON tenders(status);
CREATE INDEX idx_tenders_created_at ON tenders(created_at DESC);
```

---

## 5. Step-by-Step Build Instructions

> Follow these steps in strict sprint order. Each step is a direct build instruction. Do not skip any step.

---

### SPRINT 5: Export Engine (Weeks 7–8)

---

#### Step 5.1 — Collect ADQ's Word Templates

**Before writing any code, get these files from ADQ:**

```
Request from ADQ Procurement Team:
1. technical_review_template.docx   — their current Technical Review Word template
2. commercial_review_template.docx  — their current Commercial Review Word template

Save them to:
  templates/technical_review.docx
  templates/commercial_review.docx

Open each template in Word and identify:
- Every placeholder that needs to be replaced with extracted field data
- The exact text/bookmark names used for each placeholder
- Any tables that need to be populated
- Cover page fields: reviewer name, date, version number, NIT number

Document this mapping in templates/TEMPLATE_MAP.md before writing any code.
```

---

#### Step 5.2 — Build the Word Document Generator

Build `backend/app/services/export_service.py`:

```python
# The strategy: use python-docx to find and replace placeholders in the template
# Placeholders in the Word template use the format: {{field_key}}
# Example: the template contains the text "{{nit_number}}" — we replace it with the value

from docx import Document
from docx.shared import Pt, RGBColor
from copy import deepcopy
import io, os
from datetime import datetime

class ExportService:

    def generate_technical_review(
        self,
        tender_id: str,
        fields: dict,          # {field_key: value} for all verified fields
        reviewer_name: str,
        manager_name: str,
    ) -> bytes:
        """
        Load the technical_review.docx template.
        Replace all {{placeholder}} tokens with actual field values.
        Add cover page metadata.
        Return the document as bytes.
        """
        template_path = "templates/technical_review.docx"
        doc = Document(template_path)

        # Build replacement map
        replacements = {
            "{{nit_number}}":           fields.get("nit_number", "N/A"),
            "{{issuing_authority}}":    fields.get("issuing_authority", "N/A"),
            "{{work_description}}":     fields.get("work_description", "N/A"),
            "{{location_of_work}}":     fields.get("location_of_work", "N/A"),
            "{{completion_period}}":    fields.get("completion_period", "N/A"),
            "{{scope_of_work}}":        fields.get("scope_of_work", "N/A"),
            "{{technical_eligibility}}":fields.get("technical_eligibility", "N/A"),
            "{{experience_required}}":  fields.get("experience_required", "N/A"),
            "{{defect_liability_period}}": fields.get("defect_liability_period", "N/A"),
            "{{special_conditions}}":   fields.get("special_conditions", "N/A"),
            "{{reviewer_name}}":        reviewer_name,
            "{{manager_name}}":         manager_name,
            "{{date_generated}}":       datetime.now().strftime("%d %B %Y"),
        }

        # Replace in all paragraphs (including headers/footers)
        self._replace_in_document(doc, replacements)

        # Save to bytes buffer
        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    def generate_commercial_review(
        self,
        tender_id: str,
        fields: dict,
        reviewer_name: str,
        manager_name: str,
    ) -> bytes:
        """Same pattern as technical review but for commercial fields."""
        template_path = "templates/commercial_review.docx"
        doc = Document(template_path)

        replacements = {
            "{{nit_number}}":           fields.get("nit_number", "N/A"),
            "{{estimated_cost}}":       fields.get("estimated_cost", "N/A"),
            "{{emd_amount}}":           fields.get("emd_amount", "N/A"),
            "{{performance_security}}": fields.get("performance_security", "N/A"),
            "{{mobilisation_advance}}": fields.get("mobilisation_advance", "N/A"),
            "{{retention_money}}":      fields.get("retention_money", "N/A"),
            "{{payment_terms}}":        fields.get("payment_terms", "N/A"),
            "{{liquidated_damages}}":   fields.get("liquidated_damages", "N/A"),
            "{{arbitration_clause}}":   fields.get("arbitration_clause", "N/A"),
            "{{gst_applicability}}":    fields.get("gst_applicability", "N/A"),
            "{{income_tax_tds}}":       fields.get("income_tax_tds", "N/A"),
            "{{bid_validity}}":         fields.get("bid_validity", "N/A"),
            "{{key_dates}}":            fields.get("key_dates", "N/A"),
            "{{tender_fee}}":           fields.get("tender_fee", "N/A"),
            "{{reviewer_name}}":        reviewer_name,
            "{{manager_name}}":         manager_name,
            "{{date_generated}}":       datetime.now().strftime("%d %B %Y"),
        }

        self._replace_in_document(doc, replacements)
        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    def _replace_in_document(self, doc: Document, replacements: dict):
        """
        Replace placeholder tokens in all text runs across the document.
        Handles cases where a placeholder is split across multiple runs.
        """
        for para in doc.paragraphs:
            self._replace_in_paragraph(para, replacements)

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        self._replace_in_paragraph(para, replacements)

        # Also replace in headers and footers
        for section in doc.sections:
            for para in section.header.paragraphs:
                self._replace_in_paragraph(para, replacements)
            for para in section.footer.paragraphs:
                self._replace_in_paragraph(para, replacements)

    def _replace_in_paragraph(self, para, replacements: dict):
        """
        Join all runs, do replacement on full text, then redistribute back.
        This handles cases where {{field}} is split across multiple runs.
        """
        full_text = "".join(run.text for run in para.runs)
        new_text = full_text
        for placeholder, value in replacements.items():
            new_text = new_text.replace(placeholder, str(value))

        if new_text != full_text and para.runs:
            para.runs[0].text = new_text
            for run in para.runs[1:]:
                run.text = ""
```

---

#### Step 5.3 — Build the Export API Endpoints

Build `backend/app/routers/exports.py`:

```
POST /api/v1/tenders/{id}/export
  Body: { export_types: ["word_technical", "word_commercial", "excel", "pdf_technical"] }
  Required role: reviewer, manager, admin
  Required tender status: APPROVED (by manager)

  Steps:
  1. Verify tender status is APPROVED — return 400 if not
  2. Fetch all verified extracted_fields for this tender
  3. Fetch reviewer + manager names from users table
  4. Call ExportService.generate_technical_review() if requested
  5. Call ExportService.generate_commercial_review() if requested
  6. Call generate_excel_export() for Excel
  7. Upload each generated file to MinIO: tender-exports/{tender_id}/{filename}_{version}
  8. Insert row into exports table for each file
  9. Increment version: SELECT MAX(version) + 1 FROM exports WHERE tender_id = {id}
  10. Return list of presigned download URLs (valid 2 hours)
  11. Log to audit_log: action='EXPORT_GENERATED', include export_types and version


GET /api/v1/tenders/{id}/exports
  Returns version history of all exports for this tender
  Columns: version, export_type, file_name, generated_by, generated_at, download_url
  Required role: all roles


GET /api/v1/tenders/{id}/exports/{export_id}/download
  Returns a fresh presigned MinIO URL for a specific export file
  URL valid for 2 hours
  Log to audit_log: action='EXPORT_DOWNLOADED'
```

---

#### Step 5.4 — Build the Excel Export

```python
# In backend/app/services/export_service.py — add this method

def generate_excel_export(self, tender_id: str, fields: list, tender_meta: dict) -> bytes:
    """
    Generate .xlsx with two sheets:
    Sheet 1: Field Extractions — all 25 fields with AI value, human value, confidence, source
    Sheet 2: Tender Summary — key commercial fields in a clean 2-column layout
    """
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()

    # ── Sheet 1: Field Extractions ──────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "Field Extractions"

    NAVY  = "0F2347"
    BLUE  = "DBEAFE"
    GREEN = "D1FAE5"
    AMBER = "FEF3C7"
    GRAY  = "F3F4F6"

    headers = ["Field Key", "Field Label", "AI Extracted Value",
               "Human Corrected Value", "Confidence %", "Status", "Source Page", "Source Text"]

    for col, header in enumerate(headers, 1):
        cell = ws1.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, color="FFFFFF", name="Arial", size=10)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(horizontal="center", wrap_text=True)

    for row_idx, field in enumerate(fields, 2):
        confidence = field.get("confidence_score", 0)
        status     = field.get("status", "")

        row_fill = GRAY if row_idx % 2 == 0 else "FFFFFF"
        if confidence < 70:    row_fill = AMBER
        if status == "NOT_FOUND": row_fill = "F9FAFB"
        if status == "VERIFIED":  row_fill = GREEN

        values = [
            field.get("field_key", ""),
            field.get("field_label", ""),
            field.get("ai_value", ""),
            field.get("human_value", "") or "",
            confidence,
            status,
            field.get("source_page", ""),
            field.get("source_text", ""),
        ]
        for col, value in enumerate(values, 1):
            cell = ws1.cell(row=row_idx, column=col, value=value)
            cell.fill = PatternFill("solid", fgColor=row_fill)
            cell.font = Font(name="Arial", size=10)
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    # Column widths
    ws1.column_dimensions["A"].width = 22
    ws1.column_dimensions["B"].width = 28
    ws1.column_dimensions["C"].width = 40
    ws1.column_dimensions["D"].width = 40
    ws1.column_dimensions["E"].width = 14
    ws1.column_dimensions["F"].width = 16
    ws1.column_dimensions["G"].width = 12
    ws1.column_dimensions["H"].width = 50
    ws1.freeze_panes = "A2"

    # ── Sheet 2: Tender Summary ─────────────────────────────────────────────
    ws2 = wb.create_sheet("Tender Summary")
    summary_fields = [
        ("NIT Number",          tender_meta.get("nit_number", "")),
        ("Title",               tender_meta.get("title", "")),
        ("Client",              tender_meta.get("client_name", "")),
        ("Estimated Cost",      tender_meta.get("estimated_cost", "")),
        ("EMD Amount",          tender_meta.get("emd_amount", "")),
        ("Performance Security",tender_meta.get("performance_security", "")),
        ("Completion Period",   tender_meta.get("completion_period", "")),
        ("Bid Validity",        tender_meta.get("bid_validity", "")),
        ("Key Dates",           tender_meta.get("key_dates", "")),
        ("Tender Fee",          tender_meta.get("tender_fee", "")),
    ]
    for row_idx, (label, value) in enumerate(summary_fields, 1):
        lc = ws2.cell(row=row_idx, column=1, value=label)
        vc = ws2.cell(row=row_idx, column=2, value=value)
        lc.font = Font(bold=True, name="Arial", size=11, color="FFFFFF")
        lc.fill = PatternFill("solid", fgColor=NAVY)
        vc.font = Font(name="Arial", size=11)
        vc.fill = PatternFill("solid", fgColor=GRAY if row_idx % 2 == 0 else "FFFFFF")
        lc.alignment = Alignment(wrap_text=True)
        vc.alignment = Alignment(wrap_text=True)
    ws2.column_dimensions["A"].width = 28
    ws2.column_dimensions["B"].width = 60

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
```

---

### SPRINT 6: Enhanced Validation Workspace (Weeks 8–9)

---

#### Step 6.1 — Build the Field Status Workflow

Update `backend/app/routers/fields.py` to support the full status workflow:

```
Field status transitions (enforce in API — reject invalid transitions):

  AI_EXTRACTED  →  NEEDS_REVIEW   (auto, when confidence < 70%)
  AI_EXTRACTED  →  VERIFIED       (reviewer clicks Verify)
  NEEDS_REVIEW  →  VERIFIED       (reviewer corrects and verifies)
  NEEDS_REVIEW  →  FLAGGED        (reviewer flags for manager attention)
  VERIFIED      →  FLAGGED        (reviewer changes mind)
  FLAGGED       →  VERIFIED       (after discussion, reviewer verifies)
  Any status    →  APPROVED       (manager only, after review)
  APPROVED      →  NEEDS_REVISION (manager rejects — sends back)

New endpoints:

PUT /api/v1/tenders/{id}/fields/{key}/status
  Body: { status: "VERIFIED" | "FLAGGED" | "NEEDS_REVIEW" }
  Validation: enforce transition rules above
  Log to audit_log: action='FIELD_STATUS_CHANGED'

POST /api/v1/tenders/{id}/fields/bulk-verify
  Body: { field_keys: ["nit_number", "emd_amount", ...] }
  Only verifies fields with confidence >= 85% — cannot bulk-verify low-confidence fields
  Useful for reviewer to approve all high-confidence fields at once

GET /api/v1/tenders/{id}/fields/progress
  Returns:
  {
    total: 25,
    verified: 18,
    needs_review: 4,
    flagged: 1,
    not_found: 2,
    ready_for_submission: false   // true when all fields are VERIFIED or NOT_FOUND
  }
```

---

#### Step 6.2 — Build the Manager Approval Workflow

Build `backend/app/routers/approvals.py`:

```
POST /api/v1/tenders/{id}/submit-for-approval
  Required role: reviewer
  Validation:
    - All fields must have status VERIFIED, NOT_FOUND, or FLAGGED
    - No fields can be in AI_EXTRACTED or NEEDS_REVIEW status
    - Return 400 with list of unverified fields if validation fails
  Steps:
    1. Update tender status: VERIFIED → PENDING_APPROVAL
    2. Create row in approvals table (submitted_by, submitted_at, version)
    3. Find all users with role=manager — send approval email to each
    4. Push WebSocket event to notify manager dashboard
    5. Log to audit_log: action='SUBMITTED_FOR_APPROVAL'


POST /api/v1/tenders/{id}/approve
  Required role: manager or admin
  Body: {}
  Steps:
    1. Update approval record: decision=APPROVED, reviewed_by, reviewed_at
    2. Update tender status: PENDING_APPROVAL → APPROVED
    3. Notify reviewer via email: "Your tender has been approved"
    4. Log to audit_log: action='TENDER_APPROVED'
    5. Return success with message "Tender approved. Export is now available."


POST /api/v1/tenders/{id}/reject
  Required role: manager or admin
  Body: { rejection_note: "Please re-check the EMD amount — value seems incorrect" }
  Steps:
    1. Update approval record: decision=REJECTED, rejection_note, reviewed_by, reviewed_at
    2. Update tender status: PENDING_APPROVAL → NEEDS_REVISION
    3. Notify reviewer via email including the rejection_note
    4. Log to audit_log: action='TENDER_REJECTED', new_value=rejection_note
    5. Return success — reviewer must fix and re-submit


GET /api/v1/tenders/{id}/approval-status
  Returns current approval record with history of all approval attempts
```

---

#### Step 6.3 — Update the Validation Workspace UI

Update `frontend/app/(app)/tenders/[id]/page.tsx`:

```
New UI elements to add:

1. PROGRESS BAR at top of right panel:
   "18 / 25 fields verified" with coloured segments
   Green = verified, Amber = needs review, Red = flagged, Grey = not found

2. FIELD STATUS BUTTONS on each field card:
   [✓ Verify]  [⚑ Flag]  [↩ Needs Review]
   Buttons only visible to Reviewer and above (hide for Viewer)
   Buttons call PUT /api/v1/tenders/{id}/fields/{key}/status

3. BULK VERIFY BUTTON at top of fields panel:
   "Verify All High-Confidence Fields (confidence ≥ 85%)"
   Shows count: "12 fields eligible"
   Calls POST /api/v1/tenders/{id}/fields/bulk-verify

4. SUBMIT FOR APPROVAL BUTTON (bottom of right panel):
   Enabled only when ready_for_submission = true
   Shows which fields are blocking if disabled (tooltip with list)
   Calls POST /api/v1/tenders/{id}/submit-for-approval

5. APPROVAL STATUS BANNER (for managers):
   When tender is PENDING_APPROVAL, show banner at top:
   "⏳ This tender is awaiting your approval"
   [✓ Approve] [✗ Reject with note] buttons
   Rejection opens a modal to enter rejection_note

6. REJECTION NOTE DISPLAY (for reviewers):
   If tender status is NEEDS_REVISION, show the rejection_note from manager
   "Manager returned this tender: [rejection_note]"
   Highlighted in amber
```

---

### SPRINT 7: Nextcloud Integration + Bulk Upload (Weeks 10–11)

---

#### Step 7.1 — Deploy and Configure Nextcloud

```
1. Run docker compose up -d nextcloud nextcloud-db
   Wait 2-3 minutes for first-time setup

2. Open http://localhost:8090 — log in with admin / admin123

3. Create a folder structure for ADQ:
   /Tenders/
   ├── Incoming/      ← users drop new tenders here
   ├── Processing/    ← platform moves files here while processing
   └── Completed/     ← platform moves files here after extraction

4. Create a Nextcloud user for the platform (service account):
   Username: tender-platform
   Password: platform_service_pass
   This account is used by the backend to access files via WebDAV

5. Grant tender-platform user access to the /Tenders/ folder

6. Note the WebDAV URL:
   http://localhost:8090/remote.php/dav/files/tender-platform/
```

---

#### Step 7.2 — Build the Nextcloud Integration Service

Build `backend/app/services/nextcloud_service.py`:

```python
import httpx, os
from typing import List

NEXTCLOUD_URL      = os.environ["NEXTCLOUD_URL"]        # http://localhost:8090
NEXTCLOUD_USER     = os.environ["NEXTCLOUD_USER"]       # tender-platform
NEXTCLOUD_PASSWORD = os.environ["NEXTCLOUD_PASSWORD"]   # platform_service_pass
WEBDAV_BASE        = f"{NEXTCLOUD_URL}/remote.php/dav/files/{NEXTCLOUD_USER}"

class NextcloudService:

    async def list_folder(self, path: str = "/Tenders/Incoming") -> List[dict]:
        """List files in a Nextcloud folder via WebDAV PROPFIND."""
        async with httpx.AsyncClient() as client:
            response = await client.request(
                "PROPFIND",
                f"{WEBDAV_BASE}{path}",
                auth=(NEXTCLOUD_USER, NEXTCLOUD_PASSWORD),
                headers={"Depth": "1"},
            )
            # Parse XML response and return list of {name, path, size, modified}
            return self._parse_propfind(response.text)

    async def download_file(self, path: str) -> bytes:
        """Download a file from Nextcloud via WebDAV GET."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{WEBDAV_BASE}{path}",
                auth=(NEXTCLOUD_USER, NEXTCLOUD_PASSWORD),
            )
            return response.content

    async def move_file(self, from_path: str, to_path: str):
        """Move a file in Nextcloud via WebDAV MOVE."""
        async with httpx.AsyncClient() as client:
            await client.request(
                "MOVE",
                f"{WEBDAV_BASE}{from_path}",
                auth=(NEXTCLOUD_USER, NEXTCLOUD_PASSWORD),
                headers={"Destination": f"{WEBDAV_BASE}{to_path}"},
            )
```

---

#### Step 7.3 — Build the Nextcloud Import API Endpoint

Build `backend/app/routers/nextcloud.py`:

```
GET /api/v1/nextcloud/browse?path=/Tenders/Incoming
  Required role: reviewer, manager, admin
  Returns: list of files in the specified Nextcloud folder
  Response: [{ name, path, size_bytes, modified_at, mime_type }]

POST /api/v1/nextcloud/import
  Required role: reviewer, manager, admin
  Body: { paths: ["/Tenders/Incoming/tender_001.pdf", "/Tenders/Incoming/tender_002.pdf"] }
  Steps for each path:
    1. Download file from Nextcloud via WebDAV
    2. Upload to MinIO: tender-raw-documents/{tender_id}/{filename}
    3. Create tenders + tender_documents records in PostgreSQL
    4. Push to Redis Stream ocr:queue
    5. Move file in Nextcloud: Incoming/ → Processing/
    6. Return list of {tender_id, file_name, status: "QUEUED"}
```

---

#### Step 7.4 — Build the Nextcloud File Picker in the UI

Update `frontend/app/(app)/import/page.tsx`:

```
Build a simple file browser UI that:

1. Calls GET /api/v1/nextcloud/browse on load
   Shows file list: name, size, date modified
   Allow navigation into subfolders

2. Checkbox selection of multiple files

3. "Import Selected" button:
   - Calls POST /api/v1/nextcloud/import with selected paths
   - Shows real-time import progress (same as direct upload)
   - Redirects to dashboard on completion

4. Also keep the drag-and-drop direct upload from Phase 1
   Show both options: "Import from Nextcloud" | "Upload from Computer"

Design note: keep it simple — a file list table with checkboxes is enough.
No need for a complex file picker modal.
```

---

#### Step 7.5 — Build Bulk Upload Support

Update `backend/app/routers/documents.py`:

```
POST /api/v1/documents/bulk-upload
  Accept: multipart/form-data with multiple files (up to 10)
  Steps:
    1. Validate each file (type, size) — return errors per file, not globally
    2. For each valid file: create tender record, upload to MinIO, push to queue
    3. Return immediately with list of {tender_id, file_name, status: "QUEUED"}
    4. Processing happens asynchronously — client polls status per tender

GET /api/v1/documents/bulk-status?tender_ids=id1,id2,id3
  Returns status of multiple tenders in one call
  Response: [{tender_id, status, page_count, updated_at}, ...]
  Useful for polling all tenders in a bulk upload at once
```

Update the dashboard UI to show a bulk upload status panel:

```
BULK UPLOAD STATUS PANEL:
- Shows all tenders from current session
- Each row: filename | status badge | processing stage | time elapsed
- Auto-refreshes every 5 seconds by calling GET /api/v1/documents/bulk-status
- "Open" button appears when status = EXTRACTION_COMPLETE
- Shows estimated completion time based on page count
```

---

### SPRINT 8: Tender Repository + Search (Weeks 11–12)

---

#### Step 8.1 — Build the Repository API

Build `backend/app/routers/repository.py`:

```
GET /api/v1/repository/tenders
  Required role: all roles
  Query parameters (all optional):
    - client_name: string (partial match)
    - state: string (exact match)
    - project_type: string (exact match)
    - status: string (exact match)
    - date_from: ISO date
    - date_to: ISO date
    - min_cost: number
    - max_cost: number
    - search: string (full-text search via PostgreSQL tsvector)
    - sort_by: created_at | estimated_cost | client_name (default: created_at DESC)
    - page: integer (default: 1)
    - per_page: integer (default: 25, max: 100)

  Implementation:
    Build dynamic SQLAlchemy query adding WHERE clauses for each provided filter.
    For search param: WHERE search_vector @@ plainto_tsquery('english', :search)
    Return paginated results with metadata:
    {
      tenders: [...],
      total: 142,
      page: 1,
      per_page: 25,
      total_pages: 6
    }


GET /api/v1/repository/tenders/{id}
  Full tender detail: metadata + all extracted fields + approval history + export history


GET /api/v1/repository/compare?tender_a={id_a}&tender_b={id_b}
  Side-by-side comparison of extracted fields between two tenders
  Response: {
    field_key: {
      label: "EMD Amount",
      tender_a: { value, confidence, status },
      tender_b: { value, confidence, status },
      different: true  // highlight in UI
    },
    ...for all 25 fields
  }


GET /api/v1/repository/stats
  Aggregate stats for dashboard widgets:
  {
    total_tenders: 142,
    tenders_this_month: 18,
    avg_processing_time_minutes: 11.4,
    avg_extraction_accuracy: 91.2,
    top_clients: [{ client_name, count }, ...],
    status_breakdown: { uploaded: 5, approved: 120, pending_approval: 17 }
  }
```

---

#### Step 8.2 — Build the Repository UI

Build `frontend/app/(app)/repository/page.tsx`:

```
LAYOUT:
┌─────────────────────────────────────────────────────────────────┐
│  HEADER: "Tender Repository" | Stats: 142 tenders | Search bar  │
├─────────────┬───────────────────────────────────────────────────┤
│  FILTERS    │  RESULTS TABLE                                     │
│  (left col) │                                                    │
│  • Client   │  NIT# | Title | Client | Cost | Status | Date |   │
│  • State    │  [View] [Compare]                                  │
│  • Type     │                                                    │
│  • Status   │  Pagination: < 1 2 3 ... 6 >                      │
│  • Date     │                                                    │
│  • Cost     │                                                    │
└─────────────┴───────────────────────────────────────────────────┘

FEATURES:
1. Search bar at top — calls API with search param, debounced 300ms
2. All filters are applied instantly on change (no submit button needed)
3. Each filter is a dropdown or date range picker
4. "Compare" button appears when exactly 2 tenders are checkbox-selected
5. Compare opens a full-page side-by-side field comparison view
6. "Export List" button: downloads filtered results as CSV
7. Status badges are colour-coded (same colours as validation workspace)
```

---

### SPRINT 9: RBAC + Notifications + Admin Portal (Weeks 13–14)

---

#### Step 9.1 — Implement Full RBAC

Update `backend/app/middleware/auth.py`:

```python
# Complete RBAC permission matrix — enforce this at API middleware level

PERMISSIONS = {
    "admin": [
        "upload_tender", "view_tenders", "edit_fields", "verify_fields",
        "submit_approval", "approve_tender", "reject_tender", "export_docs",
        "view_repository", "view_audit_log", "manage_users", "delete_tender",
        "retrigger_processing", "view_admin_panel", "view_all_tenders"
    ],
    "manager": [
        "upload_tender", "view_tenders", "edit_fields", "verify_fields",
        "submit_approval", "approve_tender", "reject_tender", "export_docs",
        "view_repository", "view_audit_log", "view_all_tenders"
    ],
    "reviewer": [
        "upload_tender", "view_tenders", "edit_fields", "verify_fields",
        "submit_approval", "export_docs", "view_repository"
    ],
    "viewer": [
        "view_tenders", "view_repository"
    ]
}

def require_permission(permission: str):
    """Dependency that checks if the current user has a specific permission."""
    def checker(user = Depends(get_current_user)):
        if permission not in PERMISSIONS.get(user.role, []):
            raise HTTPException(
                status_code=403,
                detail=f"Role '{user.role}' does not have permission: {permission}"
            )
        return user
    return checker

# Apply to every endpoint:
@router.put("/tenders/{id}/fields/{key}")
async def update_field(user = Depends(require_permission("edit_fields"))):
    ...

@router.post("/tenders/{id}/approve")
async def approve_tender(user = Depends(require_permission("approve_tender"))):
    ...

@router.delete("/tenders/{id}")
async def delete_tender(user = Depends(require_permission("delete_tender"))):
    ...
```

**Reviewer data scoping** — reviewers should only see their own tenders by default:

```python
# In repository and tender list queries:
def apply_reviewer_scope(query, user):
    if user.role == "reviewer":
        query = query.filter(Tender.uploaded_by == user.id)
    # Admin, Manager, Viewer can see all tenders
    return query
```

---

#### Step 9.2 — Build the Email Notification Service

Build `backend/app/services/email_service.py`:

```python
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from jinja2 import Environment, FileSystemLoader
import os

SMTP_HOST     = os.environ.get("SMTP_HOST", "localhost")  # mailhog in dev
SMTP_PORT     = int(os.environ.get("SMTP_PORT", "1025"))  # 1025 for mailhog, 587 for Gmail
SMTP_USER     = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
FROM_EMAIL    = os.environ.get("FROM_EMAIL", "platform@adqservices.com")

templates = Environment(loader=FileSystemLoader("templates/email"))

class EmailService:

    async def send_extraction_complete(self, to_email: str, reviewer_name: str,
                                        tender_title: str, tender_id: str):
        html = templates.get_template("extraction_complete.html").render(
            reviewer_name=reviewer_name,
            tender_title=tender_title,
            workspace_url=f"{os.environ['APP_URL']}/tenders/{tender_id}"
        )
        await self._send(
            to=to_email,
            subject=f"✅ Extraction Complete: {tender_title}",
            html_body=html
        )

    async def send_approval_required(self, to_email: str, manager_name: str,
                                      tender_title: str, tender_id: str,
                                      submitted_by: str):
        html = templates.get_template("approval_required.html").render(
            manager_name=manager_name,
            tender_title=tender_title,
            submitted_by=submitted_by,
            review_url=f"{os.environ['APP_URL']}/tenders/{tender_id}"
        )
        await self._send(
            to=to_email,
            subject=f"⏳ Approval Required: {tender_title}",
            html_body=html
        )

    async def send_approved(self, to_email: str, reviewer_name: str,
                             tender_title: str, tender_id: str):
        html = templates.get_template("approved.html").render(
            reviewer_name=reviewer_name,
            tender_title=tender_title,
            export_url=f"{os.environ['APP_URL']}/tenders/{tender_id}"
        )
        await self._send(to=to_email, subject=f"✅ Approved: {tender_title}", html_body=html)

    async def send_rejected(self, to_email: str, reviewer_name: str,
                             tender_title: str, tender_id: str, rejection_note: str):
        html = templates.get_template("rejected.html").render(
            reviewer_name=reviewer_name,
            tender_title=tender_title,
            rejection_note=rejection_note,
            workspace_url=f"{os.environ['APP_URL']}/tenders/{tender_id}"
        )
        await self._send(to=to_email, subject=f"↩ Needs Revision: {tender_title}", html_body=html)

    async def _send(self, to: str, subject: str, html_body: str):
        msg = MIMEMultipart("alternative")
        msg["From"]    = FROM_EMAIL
        msg["To"]      = to
        msg["Subject"] = subject
        msg.attach(MIMEText(html_body, "html"))

        await aiosmtplib.send(
            msg,
            hostname=SMTP_HOST,
            port=SMTP_PORT,
            username=SMTP_USER or None,
            password=SMTP_PASSWORD or None,
            start_tls=SMTP_PORT == 587  # TLS for Gmail, plain for Mailhog
        )
        # Log to notifications table after send
```

**Email templates** — create `templates/email/extraction_complete.html`:

```html
<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif; background: #f9fafb; padding: 40px;">
  <div style="max-width: 600px; margin: auto; background: white; border-radius: 8px;
              padding: 32px; border: 1px solid #e5e7eb;">
    <h2 style="color: #0F2347;">Tender Extraction Complete</h2>
    <p>Hi {{ reviewer_name }},</p>
    <p>The AI extraction for <strong>{{ tender_title }}</strong> is complete
       and ready for your review.</p>
    <a href="{{ workspace_url }}"
       style="display:inline-block; background:#1D4ED8; color:white; padding:12px 24px;
              border-radius:6px; text-decoration:none; font-weight:bold;">
      Open Validation Workspace →
    </a>
    <p style="color:#6b7280; font-size:12px; margin-top:24px;">
      ADQ Services — Tender Automation Platform
    </p>
  </div>
</body>
</html>
```

Create similar templates for: `approval_required.html`, `approved.html`, `rejected.html`.

---

#### Step 9.3 — Build the Admin Portal

Build `backend/app/routers/admin.py` and `frontend/app/(app)/admin/page.tsx`:

```
ADMIN API ENDPOINTS (all require admin role):

GET /api/v1/admin/users
  Returns all users with: id, email, name, role, is_active, last_login, tender_count

POST /api/v1/admin/users
  Create user: { email, name, role }
  Creates user in PostgreSQL (Keycloak account created separately)

PATCH /api/v1/admin/users/{id}
  Update role or deactivate: { role?, is_active? }

GET /api/v1/admin/system-health
  Returns connectivity status of all dependencies:
  {
    database: { status: "ok", latency_ms: 2 },
    redis: { status: "ok", queue_depth: 3, workers_active: 2 },
    minio: { status: "ok", buckets: 3 },
    ollama: { status: "ok", model: "llama3.1:8b", loaded: true },
    chromadb: { status: "ok", collections: 45 },
    nextcloud: { status: "ok" },
    smtp: { status: "ok" }
  }

POST /api/v1/admin/tenders/{id}/retrigger
  Body: { stage: "ocr" | "extraction" | "both" }
  Re-queues the tender for reprocessing from the specified stage
  Resets tender status and clears existing extracted fields if stage="extraction"

GET /api/v1/admin/tenders/{id}/processing-log
  Returns complete processing log: OCR times, extraction times, errors, retries

DELETE /api/v1/admin/tenders/{id}
  Soft delete: sets is_deleted=true, removes from normal queries
  Hard delete: separate endpoint, removes all records and MinIO files


ADMIN UI — frontend/app/(app)/admin/page.tsx

Tabs:
1. Users:       table of all users, role dropdown to change role, deactivate toggle
2. System:      health check cards for each service (green/red status indicators)
3. Tenders:     table of ALL tenders (admin sees everything), re-trigger and delete actions
4. Audit Log:   filterable table of all audit_log entries (user, action, date range filters)
```

---

## 6. Acceptance Criteria

> Phase 2 is NOT complete until every item below passes. Test with real ADQ tender documents.

| # | Criterion | How to Test | Pass Condition |
|---|---|---|---|
| AC-01 | Technical Review.docx generated in ADQ's exact template with all technical fields | Generate export, open in Word, verify all placeholders replaced | 100% placeholders filled, no `{{field_key}}` visible |
| AC-02 | Commercial Review.docx generated with all commercial fields and correct cover page | Generate export, verify cover page has reviewer name, date, version | Cover page and all fields correct |
| AC-03 | Export blocked if tender not APPROVED by manager | Attempt export on PENDING_APPROVAL tender via API | 400 returned with clear error message |
| AC-04 | Manager approval email arrives when reviewer submits for approval | Submit tender, check Mailhog at localhost:8025 | Email received with correct tender title and link |
| AC-05 | Reviewer receives rejection email with note when manager rejects | Manager rejects with note, check Mailhog | Email with rejection note received |
| AC-06 | v1 generated on first export; v2 on second export | Export twice for same tender, check exports table | version=1 then version=2, both files retained in MinIO |
| AC-07 | File imported from Nextcloud processes identically to direct upload | Import file from Nextcloud /Incoming folder | File processed, extraction complete, same as direct upload |
| AC-08 | 5 tenders bulk-uploaded simultaneously — all process correctly | Upload 5 tenders at once, monitor bulk status panel | All 5 complete, no cross-contamination of fields |
| AC-09 | Repository search for "NTPC" returns all tenders with NTPC as client | Seed 20 tenders with varied clients, search "NTPC" | All NTPC tenders returned, no others |
| AC-10 | Side-by-side comparison highlights differences correctly between 2 tenders | Compare 2 known tenders, verify highlighted differences | All different fields highlighted |
| AC-11 | Viewer role cannot edit fields, submit for approval, or export | Log in as viewer, try all write actions via API | All return 403 |
| AC-12 | Admin can deactivate a user — deactivated user cannot log in | Deactivate user, attempt login | Login blocked |
| AC-13 | Admin re-trigger works — FAILED tender can be reprocessed | Mark tender as FAILED, admin triggers re-extract | Tender reprocesses successfully |
| AC-14 | Bulk-verify only verifies fields with confidence ≥ 85% | Run bulk-verify on tender with mixed confidence fields | Only high-confidence fields verified; low-confidence unchanged |

---

## 7. Environment Variables & Setup Checklist

### 7.1 New Environment Variables for Phase 2

Add these to your `.env` file (in addition to all Phase 1 variables):

```env
# Nextcloud
NEXTCLOUD_URL=http://localhost:8090
NEXTCLOUD_USER=tender-platform
NEXTCLOUD_PASSWORD=platform_service_pass

# Email (dev — Mailhog)
SMTP_HOST=localhost
SMTP_PORT=1025
SMTP_USER=
SMTP_PASSWORD=
FROM_EMAIL=platform@adqservices.com

# Email (production — Gmail free SMTP)
# SMTP_HOST=smtp.gmail.com
# SMTP_PORT=587
# SMTP_USER=your_gmail@gmail.com
# SMTP_PASSWORD=your_app_password   # Generate at Google Account > App Passwords
# FROM_EMAIL=your_gmail@gmail.com

# App URL (for email links)
APP_URL=http://localhost:3000

# OpenSearch (for logs)
OPENSEARCH_URL=http://localhost:9200
```

### 7.2 Phase 2 Pre-Build Checklist

| # | Check | Command | Expected |
|---|---|---|---|
| ✓ | Phase 1 all AC passing | Run Phase 1 AC checklist | All 12 pass |
| ✓ | ADQ Word templates received | Check templates/ folder | 2 .docx files present |
| ✓ | Template placeholders mapped | Check TEMPLATE_MAP.md | All fields documented |
| ✓ | Nextcloud running | curl http://localhost:8090/status.php | `{"installed":true}` |
| ✓ | Mailhog running | curl http://localhost:8025 | Web UI loads |
| ✓ | OpenSearch running | curl http://localhost:9200 | cluster info JSON |
| ✓ | Phase 2 DB migration run | alembic upgrade head | "Running upgrade 001 -> 002" |
| ✓ | New tables exist | psql -c '\dt' | approvals, notifications visible |
| ✓ | Email sends via Mailhog | Run email test script | Email appears in Mailhog UI |
| ✓ | Word export generates | Run export test script | .docx file opens correctly |

### 7.3 Python Dependencies to Add

Add to `backend/requirements.txt`:

```
python-docx==1.1.2
WeasyPrint==62.3
aiosmtplib==3.0.1
Jinja2==3.1.4
httpx==0.27.0
```

Add to `backend/requirements.txt` (also needed):

```
openpyxl==3.1.2   # already in Phase 1 — confirm present
```

---

## 8. Master Prompt for Antigravity

> Copy everything between the dividers and give it to Antigravity as the single authoritative Phase 2 brief.

---

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 2 BUILD BRIEF — AI TENDER AUTOMATION PLATFORM
For: Antigravity Development Team
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PREREQUISITE
Phase 1 must be fully complete and UAT-passed.
You are extending the existing codebase — not starting a new project.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MISSION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Transform the Phase 1 AI extraction engine into a complete end-to-end
business workflow. By the end of Phase 2, an ADQ reviewer can:
  1. Import a tender from Nextcloud or upload directly
  2. AI extracts all 25 fields (from Phase 1)
  3. Reviewer verifies fields in the validation workspace
  4. Reviewer submits to manager for approval
  5. Manager approves or rejects with a note
  6. On approval: Technical Review.docx + Commercial Review.docx
     auto-generated in ADQ's Word templates
  7. Reviewer downloads the review documents
  — Zero manual formatting. Zero copy-paste. —

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FREE STACK — PHASE 2 NEW ADDITIONS (all paid services replaced)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
All Phase 1 services remain unchanged. New additions:

Document Generation:  python-docx v1.x (MIT) + Jinja2 (BSD)
Excel Export:         openpyxl (MIT) — already in Phase 1
PDF Export:           WeasyPrint (BSD)
Email:                aiosmtplib + Mailhog (dev) / Gmail SMTP (prod)
File Import:          Nextcloud self-hosted (AGPL) via WebDAV API
Full-text Search:     PostgreSQL tsvector + GIN index (built-in, free)
Log Storage:          OpenSearch (Apache 2.0) — replaces ELK Stack

DO NOT USE: Microsoft Graph API, Azure Communication Services,
            Azure AI Search, ELK Stack

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WHAT TO BUILD — 5 SPRINTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Sprint 5 (Weeks 7-8):   Export Engine
  - Collect ADQ's Word templates, map all {{placeholders}}
  - python-docx generator for Technical Review + Commercial Review
  - openpyxl Excel export (2 sheets: Field Extractions + Tender Summary)
  - WeasyPrint PDF export
  - Version control: v1, v2, v3 — all versions retained in MinIO
  - POST /api/v1/tenders/{id}/export endpoint

Sprint 6 (Weeks 8-9):   Enhanced Validation Workspace
  - Field status workflow: AI_EXTRACTED → NEEDS_REVIEW → VERIFIED → APPROVED
  - Bulk-verify button (only fields with confidence ≥ 85%)
  - Manager approval workflow (submit → approve/reject with note)
  - Approval emails via Mailhog/SMTP
  - Submit-for-approval blocked until all fields verified

Sprint 7 (Weeks 10-11): Nextcloud Integration + Bulk Upload
  - Deploy Nextcloud via Docker, configure /Tenders/Incoming folder
  - WebDAV integration: browse, download, move files
  - Nextcloud file picker in the UI
  - Bulk upload: up to 10 tenders simultaneously
  - Bulk status dashboard (polls all tenders every 5 seconds)

Sprint 8 (Weeks 11-12): Tender Repository
  - PostgreSQL tsvector full-text search with GIN index
  - Filter by: client, state, project_type, status, date, cost range
  - Paginated results (25/page)
  - Side-by-side field comparison between any two tenders
  - Repository stats API for dashboard widgets

Sprint 9 (Weeks 13-14): RBAC + Notifications + Admin Portal
  - Full RBAC permission matrix enforced at API level (not just frontend)
  - Reviewer data scoping (reviewers see own tenders only by default)
  - Email notifications: extraction complete, approval required, approved, rejected
  - Admin portal: user management, system health, re-trigger, audit log viewer

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CRITICAL RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1.  Export is BLOCKED unless tender status = APPROVED by a manager
2.  Submission for approval is BLOCKED unless all fields are VERIFIED or NOT_FOUND
3.  Bulk-verify ONLY applies to fields with confidence ≥ 85% — never force-verify low-confidence
4.  Every approval action (submit, approve, reject) writes to audit_log — IMMUTABLE
5.  Version numbers increment on every export — previous versions are NEVER deleted
6.  RBAC enforced at API middleware level — do not rely on frontend-only guards
7.  Reviewers can only see their own tenders (unless admin/manager overrides)
8.  All emails logged to notifications table with sent status
9.  DO NOT use Microsoft Graph API — use Nextcloud WebDAV instead
10. DO NOT use ELK Stack — use OpenSearch (Apache 2.0) instead
11. Word template placeholders use {{field_key}} format — replace ALL of them
12. The audit_log table must remain APPEND-ONLY — no UPDATE or DELETE ever

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PHASE 2 IS DONE WHEN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
An ADQ Manager can:
  1. Log in, see all pending approvals on their dashboard
  2. Open a tender, review all verified fields, approve it
  3. Receive the auto-generated Technical Review.docx and
     Commercial Review.docx in ADQ's exact template format
  4. Download both documents — ready to present to management

An ADQ Reviewer can:
  1. Import a tender from Nextcloud OR upload directly
  2. Bulk-upload up to 10 tenders at once
  3. Verify extracted fields with the status workflow
  4. Submit for manager approval with one click
  5. Search and filter all past tenders in the repository
  6. Compare any two tenders side by side

An ADQ Admin can:
  1. Manage all users and roles
  2. See system health of all services
  3. Re-trigger any failed tender without touching the database
  4. View the full immutable audit log

Full technical specifications, DB schema, code templates, API specs,
and acceptance criteria are in the Phase 2 Build Prompt document.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

*Prepared by: Aditya & Team — AI Engineering*
*Contact: arjun.dutta@adqservices.com*

> This document is the intellectual property of the development team. It does not constitute a legally binding agreement. A formal Statement of Work governs the engagement.
