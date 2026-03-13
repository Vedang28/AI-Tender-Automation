# AI-Enabled Tender Document Automation Platform
**Requirements · Architecture · Technology Stack · Delivery Plan · Licences**

---

| Field | Detail |
|---|---|
| **Prepared For** | ADQ Services — Engineering & Procurement Division |
| **Document Type** | Technical Proposal — Architecture & Implementation |
| **Standard** | As per Indian IT/Software Development Standards (MeitY Guidelines) |
| **Version** | v1.0 — March 2026 |
| **Classification** | Confidential — Restricted Circulation |

> This document is prepared exclusively for ADQ Services. All intellectual property, architecture diagrams, and technical specifications contained herein are proprietary. Reproduction or distribution without written consent is prohibited.

---

## Table of Contents

1. [Executive Overview](#1-executive-overview)
2. [Problem Statement](#2-problem-statement)
3. [Functional Requirements](#3-functional-requirements)
4. [Non-Functional Requirements](#4-non-functional-requirements)
5. [System Architecture](#5-system-architecture)
6. [Data Flow Diagrams](#6-data-flow-diagrams)
7. [Technology Stack](#7-technology-stack)
8. [Integration Architecture](#8-integration-architecture)
9. [Phased Delivery Plan](#9-phased-delivery-plan)
10. [Licences & Legal Obligations](#10-licences--legal-obligations)
11. [Summary & Next Steps](#11-summary--next-steps)

---

## 1. Executive Overview

### 1.1 Background & Context

Infrastructure and EPC (Engineering, Procurement & Construction) companies in India participate in a high volume of tenders — typically from Government bodies (CPWD, MES, PWD, Railways, NTPC, SECI), PSUs, and private developers. Each tender is a 100 to 500+ page document containing technical specifications, commercial terms, financial requirements, statutory clauses, and regulatory conditions.

Processing a single tender manually requires a multi-person engineering team reading through hundreds of pages, manually copying data into review templates, cross-checking figures, and preparing two separate review documents — a Technical Review and a Commercial Review. This process is error-prone, time-consuming, and creates bottlenecks during peak bidding seasons.

The proposed platform automates this entire pipeline using AI — from document ingestion through OCR, AI-powered field extraction, human-in-the-loop validation, and auto-generation of standardised review documents — **reducing processing time from days to under 15 minutes per tender**.

### 1.2 What This Document Covers

- **Problem Statement** — what is broken in the current process
- **Functional Requirements** — what the system must do
- **Non-Functional Requirements** — performance, security, compliance
- **System Architecture** — complete architecture with all components
- **Data Flow Diagrams (DFD)** — end-to-end, sub-system, and error-handling flows
- **Technology Stack** — tools, frameworks, databases, and AI models
- **Integration Architecture** — Microsoft 365, OneDrive, SharePoint
- **Security Architecture** — authentication, authorisation, audit
- **Phased Delivery Plan** — what gets built, in what order, and why
- **Licences & Legal Obligations** — all third-party licences, compliance, and regulatory requirements applicable to an Indian mid-size enterprise

### 1.3 Scope

| In Scope | Out of Scope |
|---|---|
| AI-based tender document ingestion & OCR | Mobile native application (iOS/Android) |
| Field extraction for 25+ standardised tender fields | Automated tender submission to portals |
| Confidence scoring & validation workspace | Financial modelling or bid preparation |
| Auto-generation of Technical and Commercial Review documents | Integration with CPP Portal or GeM Portal (Phase 4) |
| Tender repository and full-text search | ERP or SAP integration (future scope) |
| Role-based access control (Admin, Manager, Reviewer, Viewer) | Hardware procurement or server setup |
| Microsoft OneDrive / SharePoint integration | |
| Audit log and field traceability | |
| Web-based application (desktop & tablet) | |

---

## 2. Problem Statement

### 2.1 Current State of Tender Processing

When a new tender is received — either as a PDF attachment, a scanned document, or downloaded from a government portal — the following manual workflow is currently followed:

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | **Tender Document Received** — PDF or scanned document received via email, government portal, or USB drive | Procurement Team | Email / Manual |
| 2 | **Manual Reading & Annotation** — Engineers read 100–500 pages manually, use sticky notes or printouts to annotate key sections | 2–3 Engineers | Paper / MS Word |
| 3 | **Data Entry into Review Template** — Fields manually typed into Technical Review and Commercial Review Excel/Word templates. No automation. | Junior Engineer | Excel / Word |
| 4 | **Cross-Check & Verification** — Senior engineer re-reads source document to verify each entry. High risk of missed or misread fields. | Senior Engineer | Manual |
| 5 | **Internal Review Meeting** — Review meeting held to finalise the summary before management presentation. Delays common. | Team + Management | Meeting |
| 6 | **Final Document Shared** — Completed review document emailed or printed. No version control. No audit trail. | Procurement Head | Email / Print |

### 2.2 Pain Points Identified

| Pain Point | Impact on Business |
|---|---|
| Time per tender: 3–5 days | Bottleneck during peak bidding seasons. Tenders missed due to deadline pressure. |
| Manual data entry errors | Critical commercial figures (EMD, performance security, payment terms) misread or mistyped, leading to bid disqualifications. |
| No version control | Impossible to track which version of a review document was used for bidding. Compliance risk. |
| No institutional memory | Leaving employees take tender knowledge with them. No searchable repository of past tenders. |
| No audit trail | Cannot prove who reviewed what, when. Risk in case of disputes or RTI queries. |
| Inconsistent output format | Different engineers produce differently formatted reviews. Management cannot compare tenders easily. |
| Scalability limit | Cannot process more than 4–5 tenders concurrently without adding headcount. |

### 2.3 The Opportunity

By applying AI-based document processing, Optical Character Recognition (OCR), Retrieval-Augmented Generation (RAG), and structured extraction — the platform can process a 300-page tender, extract all required fields with source references, score confidence levels, and produce a review-ready document **in under 15 minutes** — with full traceability and audit trail.

---

## 3. Functional Requirements

### 3.1 Document Ingestion Requirements

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| FR-01 | System shall accept PDF files (both text-based and image/scanned) up to 500 pages | Must Have | Phase 1 |
| FR-02 | System shall accept Microsoft Word (.docx, .doc) format tender documents | Must Have | Phase 1 |
| FR-03 | System shall support drag-and-drop file upload from the web interface | Must Have | Phase 1 |
| FR-04 | System shall support document import from Microsoft OneDrive and SharePoint | Should Have | Phase 2 |
| FR-05 | System shall provide upload progress indication and processing status updates | Must Have | Phase 1 |
| FR-06 | System shall validate file format and size before upload (reject invalid files with clear error message) | Must Have | Phase 1 |
| FR-07 | System shall process bulk upload of multiple tenders simultaneously (async queue) | Should Have | Phase 2 |

### 3.2 AI Extraction Requirements

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| FR-10 | System shall extract minimum 25 predefined fields from every tender document | Must Have | Phase 1 |
| FR-11 | Each extracted field shall include a confidence score (0–100%) indicating AI certainty | Must Have | Phase 1 |
| FR-12 | Each extracted field shall reference the source: document page number and paragraph text | Must Have | Phase 1 |
| FR-13 | System shall return 'Not Found' rather than hallucinate a value for fields not present in the tender | Must Have | Phase 1 |
| FR-14 | System shall extract tabular data (BOQ, schedule of rates) preserving table structure | Should Have | Phase 2 |
| FR-15 | System shall support extraction of addenda and corrigenda issued after original tender | Should Have | Phase 2 |
| FR-16 | System shall process Hindi language tender documents (Devanagari OCR) | Nice to Have | Phase 3 |

#### Standard Fields to be Extracted (25 Core Fields)

| Technical Fields | Commercial / Legal Fields |
|---|---|
| 1. Tender / NIT Number | 14. Bid Validity Period |
| 2. Issuing Authority / Client | 15. Mobilisation Advance % |
| 3. Work Description | 16. Retention Money % |
| 4. Location of Work | 17. Price Escalation Clause |
| 5. Estimated Cost / PAC | 18. Liquidated Damages clause |
| 6. EMD Amount & Form | 19. Arbitration clause |
| 7. Performance Security % | 20. Payment Terms |
| 8. Defect Liability Period | 21. GST Applicability |
| 9. Project Completion Period | 22. Income Tax / TDS clauses |
| 10. Scope of Work Summary | 23. Key Submission Dates |
| 11. Technical Eligibility Criteria | 24. Tender Fee |
| 12. Previous Experience Required | 25. Special Conditions / Deviations |
| 13. Turnover Requirement | |

### 3.3 Validation Workspace Requirements

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| FR-20 | System shall display extracted fields alongside the source document in a side-by-side view | Must Have | Phase 1 |
| FR-21 | Clicking any extracted field shall scroll the document viewer to the source page and highlight the relevant text | Must Have | Phase 1 |
| FR-22 | Reviewer shall be able to edit any extracted field value inline | Must Have | Phase 1 |
| FR-23 | Every field edit shall be logged: original AI value, corrected value, user ID, timestamp | Must Have | Phase 1 |
| FR-24 | Reviewer shall be able to mark each field as Verified, Flagged, or Pending | Must Have | Phase 2 |
| FR-25 | System shall flag fields with confidence score below 70% for mandatory human review | Must Have | Phase 1 |

### 3.4 Export & Report Generation Requirements

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| FR-30 | System shall auto-generate a Technical Review document in the organisation's standard Word template | Must Have | Phase 2 |
| FR-31 | System shall auto-generate a Commercial Review document in the organisation's standard Word template | Must Have | Phase 2 |
| FR-32 | Export shall be available in Word (.docx), Excel (.xlsx), and PDF formats | Must Have | Phase 2 |
| FR-33 | Exported document shall include a cover page, revision number, and reviewer name | Should Have | Phase 2 |
| FR-34 | System shall maintain version history for all exported documents | Should Have | Phase 2 |

### 3.5 Repository & Search Requirements

| ID | Requirement | Priority | Phase |
|---|---|---|---|
| FR-40 | All processed tenders shall be stored in a searchable repository | Must Have | Phase 2 |
| FR-41 | Repository shall support filters: Issuing Authority, State, Project Type, Voltage Level, Status, Date Range | Must Have | Phase 2 |
| FR-42 | Repository shall support full-text search across all tender documents | Should Have | Phase 3 |
| FR-43 | User shall be able to compare extracted fields across two tenders side-by-side | Nice to Have | Phase 3 |

---

## 4. Non-Functional Requirements

### 4.1 Performance

| Metric | Requirement | Notes |
|---|---|---|
| Document Processing Time | ≤ 15 minutes for a 300-page tender | End-to-end from upload to extraction complete |
| UI Response Time | < 2 seconds for page loads | Measured under normal load (10 concurrent users) |
| Extraction Accuracy Target | > 85% fields correctly extracted | Measured against human-verified ground truth |
| Concurrent Users | Up to 20 simultaneous users | Reviewers, managers, and admins combined |
| File Size Limit | Up to 100 MB per file | Covers scanned tenders up to ~500 pages |
| System Availability | 99.5% uptime (business hours) | Excluding planned maintenance windows |

### 4.2 Security

| Security Domain | Requirement |
|---|---|
| Authentication | All users must authenticate via Azure Active Directory / Microsoft Entra ID with MFA enabled. No local username/password. |
| Authorisation | Role-Based Access Control (RBAC) enforced at API level. Four roles: Admin, Manager, Reviewer, Viewer. |
| Data in Transit | All communication encrypted using TLS 1.3. HTTPS enforced on all endpoints. No unencrypted channels. |
| Data at Rest | All stored documents and extracted data encrypted with AES-256. Database encryption enabled. |
| Audit Logging | All actions (login, upload, edit, export, delete) logged with user ID, IP address, and timestamp. Logs immutable. |
| Data Residency | All data must reside within India. Cloud region: India (Central or South). No cross-border data transfer. |
| Input Validation | All API inputs validated and sanitised. Protection against SQL injection, XSS, and file inclusion attacks. |

### 4.3 Compliance — Indian Context

As a mid-size Indian enterprise handling potentially sensitive procurement and bidding data, the following compliance frameworks are applicable:

| Compliance Framework | Applicability | Action Required |
|---|---|---|
| DPDP Act, 2023 | India's Digital Personal Data Protection Act. Applies if system stores employee or partner personal data. | Implement data consent, retention policy, and data principal rights. |
| IT Act, 2000 & Amendments | Governs electronic documents, digital signatures, and data security obligations. | Ensure audit logs, access controls, and no unauthorised data access. |
| CERT-In Guidelines (2022) | CERT-In Directions mandate incident reporting within 6 hours and 180-day log retention. | Retain logs for minimum 180 days. Incident response procedure required. |
| ISO 27001 | Recommended information security management standard for enterprise systems. | System design aligned with ISO 27001 controls. Client may seek certification. |
| Companies Act, 2013 | Governs record keeping obligations for corporate documents. | Document retention policy aligned with 8-year record keeping requirement. |
| GST Compliance | Tender documents often reference GST applicability and HSN codes. | Extraction fields include GST clauses. No tax filing integration in scope. |

---

## 5. System Architecture

### 5.1 Architecture Overview

The platform is designed as a layered microservices architecture with clear separation of concerns. Each layer is independently deployable and communicates via well-defined APIs. The architecture is event-driven to handle asynchronous document processing without blocking the user interface.

> **Architecture Principle:** The system follows a 'Human-in-the-Loop AI' pattern — AI does the heavy lifting, but a human always reviews and approves before final output is generated. This ensures accuracy, legal defensibility, and trust.

| Layer | Components |
|---|---|
| **Presentation Layer** | Next.js Web Application (Validation Workspace · Repository · Dashboard) · Microsoft OneDrive / SharePoint (Document Source Integration) |
| **API Gateway Layer** | FastAPI API Gateway · Azure AD / Entra ID Authentication · JWT Token Validation · RBAC Middleware · Rate Limiting · Request Routing |
| **Service Layer** | Document Ingestion Service · Document Processing Service · AI Extraction Service · Validation Service · Export Service · Repository Service · Notification Service |
| **AI / ML Layer** | OCR Engine (Azure Document Intelligence) · Text Chunking Engine · Embedding Model · Vector Store (Azure AI Search / Qdrant) · LLM Orchestration (LangChain/LangGraph) · GPT-4o Extraction Engine · Confidence Scoring Engine |
| **Data Layer** | PostgreSQL (Primary Database) · Azure Blob Storage / S3-compatible (Raw Document Storage) · Vector Database (Embeddings Store) · Redis (Caching & Session Store) |
| **Infrastructure Layer** | Message Queue (Azure Service Bus / RabbitMQ) · Docker Containers · Container Orchestration · CI/CD Pipeline (GitHub Actions) · Monitoring (Azure Monitor / Grafana) · Centralised Logging (ELK Stack) |

### 5.2 Microservices Architecture

The system is composed of seven independent services. Each service owns its domain, manages its own data, and exposes a REST API. Services communicate synchronously via the API Gateway for user-initiated actions, and asynchronously via the message queue for background processing.

#### SVC-01 — Document Ingestion Service

**Responsibility:** Accepts file uploads from UI, OneDrive, and SharePoint. Validates file format and size. Stores raw document in Blob Storage. Publishes a `document.received` event to the message queue. Returns upload status to the UI.

- **Technology:** FastAPI · Python · Azure Blob SDK · Azure Service Bus
- **Key APIs:** `POST /api/v1/documents/upload` · `GET /api/v1/documents/{id}/status`

#### SVC-02 — Document Processing Service

**Responsibility:** Subscribes to `document.received` events. Runs OCR on image-based or scanned documents. Extracts raw text, tables, and layout information from all pages. Produces a structured JSON representation of the document. Publishes `document.parsed` event.

- **Technology:** Python · Azure Document Intelligence · Docling · PyMuPDF
- **Key APIs:** Internal service — triggered via queue event

#### SVC-03 — AI Extraction Service

**Responsibility:** Subscribes to `document.parsed` events. Splits document into semantic chunks. Generates vector embeddings for each chunk. For each required field, runs a RAG query to retrieve relevant chunks. Calls GPT-4o to extract the field value. Assigns confidence score. Returns structured extraction result. Publishes `extraction.complete` event.

- **Technology:** Python · LangChain · LangGraph · Azure OpenAI · Azure AI Search
- **Key APIs:** Internal service — triggered via queue event

#### SVC-04 — Validation Service

**Responsibility:** Stores all extracted fields in PostgreSQL. Provides CRUD APIs for the validation workspace UI. Handles field edits by reviewers — stores original AI value, new value, user ID, and timestamp. Tracks field status (AI-extracted, Human-Verified, Flagged). Provides audit log endpoint.

- **Technology:** FastAPI · PostgreSQL · Prisma ORM · Python
- **Key APIs:** `GET/PUT /api/v1/tenders/{id}/fields` · `GET /api/v1/tenders/{id}/audit-log`

#### SVC-05 — Export Service

**Responsibility:** Triggered when reviewer marks tender as Ready for Export. Fetches all verified fields from Validation Service. Applies organisation's review document templates. Generates Technical Review (Word), Commercial Review (Word), and Summary (Excel). Returns download links. Maintains version history.

- **Technology:** Python · python-docx · openpyxl · ReportLab · Jinja2 templates
- **Key APIs:** `POST /api/v1/tenders/{id}/export` · `GET /api/v1/tenders/{id}/exports`

#### SVC-06 — Repository Service

**Responsibility:** Maintains the tender knowledge base. Provides advanced search and filter APIs. Supports filters by Client, State, Voltage Level, Project Type, Date, Status. Enables comparison of fields across tenders. Powers the analytics dashboard.

- **Technology:** FastAPI · PostgreSQL · Azure AI Search / Elasticsearch
- **Key APIs:** `GET /api/v1/repository/search` · `GET /api/v1/repository/tenders` · `GET /api/v1/repository/compare`

#### SVC-07 — Authentication & User Service

**Responsibility:** Handles Azure AD / Entra ID SSO integration. Validates JWT tokens on all requests. Manages user roles and permissions (RBAC). Maintains user session. Provides user management APIs for Admin.

- **Technology:** FastAPI · Azure AD MSAL library · JWT · Python
- **Key APIs:** `POST /api/v1/auth/login` · `GET /api/v1/auth/me` · Admin user management endpoints

### 5.3 Database Schema Overview

The primary data store is PostgreSQL. The schema is designed around five core entities, with full normalisation and audit columns on all tables.

| Table / Entity | Key Columns | Purpose |
|---|---|---|
| `users` | id, azure_oid, email, name, role (ENUM), is_active, created_at | All platform users synced from Azure AD |
| `tenders` | id, nit_number, title, client_name, uploaded_by, status (ENUM), created_at, updated_at | Master record for each tender document |
| `tender_documents` | id, tender_id, file_name, blob_url, mime_type, page_count, processing_status | Raw document files in blob storage |
| `extracted_fields` | id, tender_id, field_key, ai_value, human_value, confidence_score, source_page, source_text, status (ENUM), reviewed_by, reviewed_at | All extracted field values with audit info |
| `audit_log` | id, tender_id, user_id, action, field_key, old_value, new_value, ip_address, timestamp | Immutable audit trail of all user actions |
| `exports` | id, tender_id, export_type, version, blob_url, generated_by, generated_at | All generated review documents and their versions |

---

## 6. Data Flow Diagrams

### 6.1 Level 0 DFD — System Context Diagram

| External Actor | Data Flow INTO System | Data Flow OUT of System |
|---|---|---|
| Reviewer / Engineer | Tender documents (PDF/Word), field corrections, field approvals | Extraction results, validation workspace, review documents |
| Manager / Admin | User role assignments, system configuration | Analytics dashboard, tender repository, audit reports |
| Microsoft OneDrive / SharePoint | Tender documents (API pull) | Exported review documents (write-back, optional) |
| Azure Active Directory | User identity, group memberships | Authentication tokens (JWT) |
| Azure OpenAI (GPT-4o) | Structured extraction prompts + context chunks | Extracted field values + confidence scores |
| Azure Document Intelligence | Raw document pages (image/PDF) | Extracted text, tables, layout JSON |

### 6.2 Level 1 DFD — Main Data Flows

| P# | Process | Input Data Flow | Output Data Flow |
|---|---|---|---|
| P1 | Document Ingestion | Raw file from User UI / OneDrive | Stored document + queue event |
| P2 | OCR & Text Extraction | Raw document (images/PDF) from storage | Structured text + table JSON |
| P3 | Document Chunking | Full document text from P2 | Semantic text chunks (500–1000 tokens) |
| P4 | Embedding Generation | Text chunks from P3 | Vector embeddings stored in vector DB |
| P5 | RAG Field Extraction | Field query + retrieved chunks from vector DB → GPT-4o | Extracted values + confidence + source |
| P6 | Validation Workspace | Extracted fields from P5 + user corrections | Verified field set + audit log entries |
| P7 | Review Document Export | Verified fields from P6 + templates | Word / Excel / PDF review documents |
| P8 | Repository & Search | Verified tender metadata from P6 | Searchable tender records + analytics |

### 6.3 Level 2 DFD — End-to-End Processing Flow

#### Stage 1 — Document Ingestion & Storage

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | User uploads tender document via web UI. Drag-and-drop or browse. File validated (type, size). Upload progress shown. | User / Web App | Next.js · FastAPI |
| 2 | Ingestion Service receives and validates the file. MIME type verified. Duplicate check against NIT number. Auth token verified. | Ingestion Service | FastAPI · Azure AD |
| 3 | Raw document stored in Blob Storage. File uploaded to Azure Blob / S3. Unique blob URL generated. Metadata saved to PostgreSQL `tender_documents` table. | Ingestion Service → Storage | Azure Blob SDK |
| 4 | `document.received` event published to message queue. Event payload contains `tender_id`, `blob_url`, `mime_type`, `page_count` estimate. | Ingestion Service → Queue | Azure Service Bus |

#### Stage 2 — OCR & Document Parsing

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | Document Processing Service picks up `document.received` event. Async worker pulls event from queue. Event guarantees at-least-once delivery. | Doc Processing Service | Azure Service Bus |
| 2 | OCR pipeline runs on the raw document. For image-based / scanned PDFs: Azure Document Intelligence extracts text, layout, and tables. For text-based PDFs: PyMuPDF extracts directly. | OCR Engine | Azure Doc Intelligence |
| 3 | Table extraction preserves structure. All detected tables (BOQ, SOR, Condition sheets) extracted with row/column structure. Essential for commercial field extraction. | Table Extractor | Azure Doc Intelligence |
| 4 | Document JSON produced — one entry per page. Output: `[{page: 1, text: '...', tables: [...], layout: {...}}, ...]`. Stored in blob storage and passed via event. | Doc Processing Service | Python · Azure Blob |
| 5 | `document.parsed` event published to queue. Event payload: `tender_id`, `parsed_blob_url`, `page_count`, `processing_time_ms`. | Doc Processing Service → Queue | Azure Service Bus |

#### Stage 3 — AI Extraction Pipeline (RAG)

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | AI Extraction Service picks up `document.parsed` event. Async worker subscribes to queue. One event triggers full extraction for the tender. | AI Extraction Service | LangChain / LangGraph |
| 2 | Document split into semantic chunks. Text divided into overlapping chunks of 800 tokens with 100-token overlap. Overlap ensures boundary terms are not lost. | Chunking Engine | LangChain TextSplitter |
| 3 | Vector embeddings generated for each chunk. Each chunk converted to a 1536-dimensional embedding vector. Stored in the vector database indexed by `tender_id`. | Embedding Model | Azure text-embedding-3-small |
| 4 | **For each field:** semantic search retrieves top-k chunks. Query example: "Earnest Money Deposit amount and form of payment". Vector DB returns top 4 most relevant chunks. | Vector DB | Azure AI Search / Qdrant |
| 5 | Extraction prompt constructed with retrieved context. Prompt = System Instructions + Field Schema + Retrieved Chunks. Field schema specifies expected data type, format, and fallback. | Prompt Engine | LangChain · Jinja2 |
| 6 | GPT-4o extracts field value and cites source. Model returns: `{value: '2.5% of estimated cost', confidence: 88, source_page: 12, source_text: '...the EMD shall be...'}` | Azure OpenAI GPT-4o | Azure OpenAI API |
| 7 | Pydantic validation of extraction output. Schema validated. Type coerced. If value missing: `status = 'NOT_FOUND'`. If confidence < 70%: `status = 'NEEDS_REVIEW'`. | Validation Engine | Pydantic · Python |
| 8 | All extracted fields stored in `extracted_fields` table. Batch insert: `{field_key, ai_value, confidence_score, source_page, source_text, status}` for all 25+ fields. | Validation Service → DB | PostgreSQL |
| 9 | `extraction.complete` event published. UI receives WebSocket notification. Tender status updated to `EXTRACTION_COMPLETE`. Reviewer notified. | AI Extraction Service → Queue → UI | WebSocket · Service Bus |

#### Stage 4 — Human Validation

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | Reviewer opens Validation Workspace. Web UI presents side-by-side layout: left panel = PDF document viewer, right panel = extracted fields list. | Reviewer / Web App | Next.js · react-pdf |
| 2 | Reviewer clicks a field — document scrolls to source. Clicking EMD field scrolls PDF viewer to page 12, highlights the source sentence. Reviewer sees exactly where AI got the value. | Validation Workspace UI | react-pdf annotations |
| 3 | Reviewer verifies or corrects the value. If correct: marks as Verified (green tick). If wrong: types correct value, clicks Save. Old value preserved. | Reviewer | Web UI |
| 4 | Correction written to `audit_log` table. `INSERT: {tender_id, user_id, field_key, old_value: 'AI value', new_value: 'corrected value', timestamp, ip_address}`. | Validation Service → DB | PostgreSQL |
| 5 | All 25 fields verified — Reviewer marks tender Ready for Export. Only allowed when all fields have `status = VERIFIED or ACCEPTED`. Manager may be required to approve (configurable). | Reviewer → Manager (optional) | RBAC Workflow |

#### Stage 5 — Export & Repository

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | Export Service triggered on approval. Fetches all verified fields from `extracted_fields` table. Fetches Jinja2 Word/Excel templates for Technical Review and Commercial Review. | Export Service | FastAPI · Jinja2 |
| 2 | Technical Review document generated. Template populated with all technical fields: scope, eligibility, timelines, specifications. Cover page with reviewer name and date. | Export Service | python-docx |
| 3 | Commercial Review document generated. Template populated with all commercial fields: EMD, performance security, payment terms, LD clauses, GST. Executive summary table. | Export Service | python-docx · openpyxl |
| 4 | Documents stored in Blob Storage and indexed in `exports` table. Version number incremented on each regeneration. Previous versions retained. Export record includes generator user ID. | Export Service → Storage → DB | Azure Blob · PostgreSQL |
| 5 | Tender metadata indexed in Repository Service. All verified fields indexed. Tender marked `COMPLETE`. Searchable by all authorised users. | Repository Service | PostgreSQL · Azure AI Search |
| 6 | Reviewer downloads review documents. Pre-signed blob URL served. User downloads `Technical Review.docx`, `Commercial Review.docx`, `Summary.xlsx`. | User / Web App | Next.js · Azure Blob |

### 6.4 Error Handling & Retry Flow

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | Processing failure detected (OCR, LLM, timeout). Any service exception is caught, logged with stack trace to centralised log. | Service / Exception Handler | Python try/except |
| 2 | Event sent to Dead Letter Queue (DLQ). Failed events moved to DLQ with failure reason and attempt count. Original message preserved. | Message Queue | Azure Service Bus DLQ |
| 3 | Automatic retry with exponential back-off. Up to 3 automatic retries. Wait: 30s, 2min, 10min. Retry count tracked in event metadata. | Retry Handler | Service Bus retry policy |
| 4 | Alert raised to Admin if all retries exhausted. Email notification sent. Tender status set to `PROCESSING_FAILED`. Admin can trigger manual retry. | Monitoring → Admin | Azure Monitor / Email |
| 5 | Partial extraction fallback. If only some fields extracted successfully, partial results saved. Remaining fields marked `EXTRACTION_FAILED`. Reviewer notified. | AI Extraction Service | PostgreSQL · WebSocket |
| 6 | Admin resolves and re-triggers processing. Admin portal allows re-triggering from any stage: re-OCR, re-extract, or manual field entry. | Admin → System | Admin API |

### 6.5 Authentication & Authorisation Flow

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | User opens the web application. Browser loads Next.js app. No session found → redirect to Azure AD login page. | User / Browser | Next.js / MSAL.js |
| 2 | User authenticates with Azure AD (SSO). User enters Microsoft credentials + MFA. Azure AD validates. Returns authorisation code. | Azure AD / Entra ID | OAuth 2.0 / OIDC |
| 3 | MSAL.js exchanges code for JWT token. Frontend exchanges auth code for ID token + access token. Tokens stored in secure memory (not localStorage). | MSAL.js / Browser | MSAL.js · OAuth2 |
| 4 | User Service validates token and fetches role. Backend decodes JWT, validates signature and expiry. Looks up user in `users` table. Returns user profile + role. | User Service / PostgreSQL | python-jose · FastAPI |
| 5 | RBAC middleware enforces permissions on every request. Every API endpoint decorated with `required_role`. Request rejected with 403 if insufficient permission. | RBAC Middleware | FastAPI Depends() |
| 6 | Token refresh handled silently by MSAL.js. Access token refreshed before expiry (typically 1 hour). User session maintained without re-login. | MSAL.js / Browser | MSAL.js token cache |

---

## 7. Technology Stack

### 7.1 Complete Technology Stack

| Layer | Technology | Component / Purpose | Rationale |
|---|---|---|---|
| Frontend | Next.js 14 (App Router) | Web application framework | SSR + SSG, excellent for data-heavy dashboards |
| Frontend | React 18 + TypeScript | UI component library | Type safety, component reuse, maintainability |
| Frontend | Tailwind CSS + shadcn/ui | Styling and UI components | Consistent design system, rapid development |
| Frontend | react-pdf (pdfjs-dist) | In-browser PDF viewer | Render 500-page PDFs in browser with annotations |
| Frontend | MSAL.js | Azure AD authentication | Official Microsoft library for MSAL OAuth2 flow |
| Frontend | TanStack Query | Server state management | Caching, background refetch, optimistic updates |
| Backend | Python FastAPI | REST API framework | Async-first, OpenAPI auto-docs, type-annotated |
| Backend | Pydantic v2 | Data validation | Schema enforcement on all inputs and LLM outputs |
| Backend | SQLAlchemy + Alembic | ORM + DB migrations | Production-grade ORM, migration management |
| Backend | python-jose | JWT token handling | Azure AD JWT validation on the backend |
| AI / LLM | Azure OpenAI (GPT-4o) | Primary extraction LLM | Enterprise SLA, India region, data privacy guaranteed |
| AI / LLM | LangChain | LLM orchestration | Prompt management, chain composition, agent tooling |
| AI / LLM | LangGraph | Multi-step AI workflows | Stateful extraction workflows, retry logic, branching |
| AI / LLM | Azure text-embedding-3-small | Vector embeddings | 1536-dim embeddings, cost-efficient, high quality |
| Document Processing | Azure Document Intelligence | OCR + Layout | Handles scanned tenders, complex tables, mixed layouts |
| Document Processing | PyMuPDF (fitz) | Text PDF parsing | Fast text extraction for text-based PDFs |
| Document Processing | Docling | Advanced doc parsing | Layout-aware parsing for complex document structures |
| Vector DB | Azure AI Search | Vector store + full-text search | Enterprise, India region, hybrid search capability |
| Primary DB | PostgreSQL 15 | Relational data store | ACID compliance, JSON columns, mature ecosystem |
| Cache | Redis | Session + query cache | Sub-millisecond reads, session store, queue throttling |
| Storage | Azure Blob Storage | Document file storage | Scalable, India region, lifecycle policies |
| Queue | Azure Service Bus | Async message queue | Enterprise-grade, DLQ, at-least-once delivery |
| Auth | Azure AD / Entra ID | Identity provider (IdP) | SSO, MFA, Indian enterprise standard |
| Export | python-docx | Word document generation | Programmatic .docx creation from templates |
| Export | openpyxl | Excel generation | Excel summary export for field data |
| Export | ReportLab / WeasyPrint | PDF generation | PDF export of review documents |
| DevOps | Docker + Docker Compose | Containerisation | Consistent environments, easy deployment |
| DevOps | GitHub Actions | CI/CD pipeline | Automated test, build, deploy on merge |
| DevOps | Azure Monitor + App Insights | Observability | Distributed tracing, metrics, alerts |
| DevOps | ELK Stack (or Azure Log Analytics) | Centralised logging | CERT-In compliant 180-day log retention |

### 7.2 AI Architecture Deep-Dive

The AI extraction pipeline uses a **Retrieval-Augmented Generation (RAG)** architecture. This approach is chosen over fine-tuning because:
- Tender documents are diverse in format and language
- RAG provides source citation per extraction, which is essential for legal defensibility
- It does not require labelled training data

| AI Component | What it Does | Why This Choice |
|---|---|---|
| Document Chunker | Splits 500-page tender into ~500 overlapping text segments of 800 tokens each | LLMs have context limits. Chunking enables retrieval of only relevant sections per field. |
| Embedding Model | Converts each text chunk into a 1536-dimensional vector capturing semantic meaning | Enables semantic search — 'EMD' query finds 'Earnest Money Deposit' even if acronym not used. |
| Vector Store | Stores all embeddings. For each field query, returns top-4 most semantically similar chunks. | Near-instantaneous retrieval across 500-page documents. Scales to thousands of tenders. |
| Extraction Prompt | Carefully engineered prompt tells GPT-4o exactly what to extract, what format to return, and what to do if not found. | Structured JSON output enforced via Pydantic. 'Return NOT_FOUND if absent' eliminates hallucination. |
| GPT-4o (LLM) | Reads retrieved chunks and extracts field value. Returns value + confidence + source citation. | Best-in-class reading comprehension. 128K context window. Available in Azure India region. |
| Confidence Scoring | Each field assigned 0–100% confidence based on source quality, keyword match strength, and LLM self-assessment. | Low-confidence fields auto-flagged for mandatory human review. Prevents errors from reaching exports. |

---

## 8. Integration Architecture

### 8.1 Microsoft 365 Integration

The platform integrates with Microsoft 365 services (OneDrive, SharePoint) via the Microsoft Graph API. This allows users to import tender documents directly from their organisation's document management system without manual download.

| # | Step | Actor / Component | Technology |
|---|---|---|---|
| 1 | User clicks 'Import from OneDrive' in web UI. Microsoft File Picker (Graph API) opens within the application. | User / Next.js | Microsoft File Picker SDK |
| 2 | OAuth2 consent flow for MS Graph scopes. User consents to Files.Read permission (or pre-consented by admin). Access token obtained. | Azure AD / Graph API | OAuth2 PKCE Flow |
| 3 | File selected — Graph API downloads to platform. `GET https://graph.microsoft.com/v1.0/me/drive/items/{id}/content`. File streamed to Ingestion Service. | Graph API → Ingestion Svc | Microsoft Graph API |
| 4 | File stored and processing begins as normal. From this point, the standard processing pipeline (OCR → Extraction → Validation) applies exactly as per Section 6.3. | All Services | Standard Pipeline |

### 8.2 Microsoft Graph API Permissions Required

The following delegated permissions must be granted by the organisation's Azure AD administrator before the Microsoft 365 integration can be activated:

| Graph API Permission | Why Required | Permission Type |
|---|---|---|
| Files.Read.All | Read files from user's OneDrive for document import | Delegated (user consent) |
| Sites.Read.All | Access SharePoint document libraries for tender import | Delegated (admin consent) |
| User.Read | Read user profile (name, email) for display and audit log | Delegated (user consent) |
| openid, profile, email | Standard OIDC scopes for authentication and SSO | Delegated (user consent) |

### 8.3 Security Architecture — RBAC Roles

| Role | Assigned To | Permissions |
|---|---|---|
| **Admin** | IT / System Administrator | Full access. User management. System configuration. Re-trigger processing. View all audit logs. Delete tenders. |
| **Manager** | Procurement Head / Team Lead | View all tenders. Assign tenders to reviewers. Approve tenders for export. Access analytics. Cannot delete. |
| **Reviewer** | Tender Engineer / Analyst | Upload tenders. Edit extracted fields. Mark fields as verified. Trigger export. View own tenders only (configurable). |
| **Viewer** | Director / Senior Management | Read-only access. View processed tenders, extracted fields, exports, and analytics. Cannot edit. |

---

## 9. Phased Delivery Plan

### 9.1 Delivery Philosophy

The platform is delivered in incremental phases — each phase producing a working, testable system. The client can validate real tenders at the end of each phase before work on the next phase begins. This reduces risk, enables early feedback, and ensures the final product precisely matches ADQ's operational workflow.

> **Phase 1 delivers a working AI extraction system on real tender documents.** Every subsequent phase builds on a tested, production-stable foundation — not on a prototype.

### 9.2 Phase Detail

---

#### Phase 1 — Foundation & POC (Weeks 1–6)

**Deliverables:**
- Project environment setup: Git repository, CI/CD pipeline, cloud infrastructure provisioning
- Document Ingestion Service: file upload, validation, Azure Blob storage
- OCR pipeline: Azure Document Intelligence integration for scanned + text PDFs
- AI Extraction Service: chunking, embedding, RAG pipeline for 25 core fields
- Confidence scoring and source citation per extracted field
- Basic Validation Workspace UI: side-by-side PDF viewer + extracted fields panel
- Source traceability: clicking a field scrolls to source page + highlights text
- Field edit capability with audit logging
- Basic Excel export of extracted fields
- Authentication: Azure AD SSO with basic role enforcement

**Phase Milestone:** Client can upload any real tender and receive AI-extracted fields in under 15 minutes. Full source traceability visible.

---

#### Phase 2 — Full Workflow Platform (Weeks 7–14)

**Deliverables:**
- Technical Review document auto-generation (Word format, ADQ template)
- Commercial Review document auto-generation (Word format, ADQ template)
- Excel summary export for all fields
- Version control for exported documents (v1, v2, re-generated versions retained)
- Enhanced validation workspace: field status workflow (AI-Extracted → Needs Review → Verified → Approved)
- Manager approval workflow before export generation
- Microsoft OneDrive and SharePoint document import integration
- Tender Repository with advanced filters (client, state, project type, date, status)
- Bulk upload support: multiple tenders processed concurrently via async queue
- Full RBAC implementation: Admin, Manager, Reviewer, Viewer roles
- Notifications: email alerts for processing completion and pending reviews
- Admin portal: user management, tender re-processing, system health view

**Phase Milestone:** Complete end-to-end workflow: from document upload to approved review document download — zero manual formatting required.

---

#### Phase 3 — Intelligence & Analytics (Weeks 15–22)

**Deliverables:**
- AI learning loop: human corrections fed back as fine-tuning signal to improve prompt accuracy over time
- Extraction accuracy dashboard: per-field accuracy rates, confidence distribution, correction frequency
- Time-saved analytics: processing time vs estimated manual time, per user and per period
- Full-text semantic search across entire tender repository (ask questions about past tenders)
- Side-by-side tender comparison: compare any two tenders field-by-field
- Hindi language support: Devanagari OCR via Azure Document Intelligence multilingual model
- REST API framework for future integrations (ERP, CPP Portal, GeM)
- Addenda and corrigendum handling: upload additional documents linked to parent tender
- Configurable extraction fields: Admin can add/remove fields without code changes

**Phase Milestone:** Platform gets smarter over time. Analytics demonstrate measurable ROI. Knowledge base becomes a strategic asset.

---

#### Phase 4 — Advanced Capabilities (Weeks 23+ / Future Scope)

**Deliverables:**
- AI risk detection: flag unusual clauses in LD, arbitration, payment terms against organisation benchmarks
- Clause comparison: highlight how a tender deviates from standard contract terms
- Historical benchmarking: compare current tender EMD, timelines, SOR rates against historical average
- CPP Portal and GeM Portal integration for automated tender discovery (subject to API availability)
- Mobile application (iOS / Android) for Viewer and Manager roles
- Digital signature integration for exported review documents (DSC compliance)

**Phase Milestone:** Platform evolves into a full Tender Intelligence system providing strategic procurement insights.

---

### 9.3 Sprint Plan — Phase 1 (Indicative)

| Sprint | Theme | Key Deliverables | Duration |
|---|---|---|---|
| Sprint 0 | Project Setup | Azure environment, GitHub repo, CI/CD, project conventions, DB schema v1, architecture review with ADQ team | Week 1 |
| Sprint 1 | Ingestion + OCR | Document upload API, Azure Blob integration, Azure Document Intelligence OCR pipeline, text extraction verified on 5 sample tenders | Weeks 2–3 |
| Sprint 2 | AI Extraction | Chunking engine, embedding model, vector DB setup, RAG pipeline, GPT-4o extraction for all 25 fields, confidence scoring | Weeks 3–4 |
| Sprint 3 | Validation UI | Side-by-side PDF viewer, extracted fields panel, click-to-source highlighting, field edit, Azure AD login | Weeks 4–5 |
| Sprint 4 | Hardening + UAT | Basic Excel export, error handling, retry logic, audit log, performance testing, UAT with ADQ team on real tenders | Week 6 |

---

## 10. Licences & Legal Obligations

> **IMPORTANT:** This section outlines all third-party licences, subscription agreements, and legal obligations that ADQ Services must be aware of before deploying this platform. Some licences carry ongoing subscription costs or usage-based fees. All items below require review with the organisation's legal and IT procurement teams.

### 10.1 Cloud Service Agreements

| Service | Provider | Agreement Type | Key Terms |
|---|---|---|---|
| Azure OpenAI Service | Microsoft Azure (India) | Azure Subscription + OpenAI Service Agreement | Data not used for model training. Data stays in Azure India region. Requires Responsible AI acceptance. |
| Azure Document Intelligence | Microsoft Azure (India) | Azure Subscription | Pay-per-use. Data processed in India region. Covered under Azure Service Agreement. |
| Azure AI Search | Microsoft Azure (India) | Azure Subscription | SLA 99.9% uptime. Data in India region. Standard Azure terms. |
| Azure Blob Storage | Microsoft Azure (India) | Azure Subscription | Standard Azure Storage terms. Geo-redundant storage option available. |
| Azure Active Directory / Entra ID | Microsoft (M365 / Azure) | Microsoft 365 / Entra ID subscription | If ADQ already uses M365: existing licence covers SSO. Additional Entra ID P1/P2 licence needed for MFA conditional access. |
| Azure Service Bus | Microsoft Azure (India) | Azure Subscription | Standard tier required for DLQ (Dead Letter Queue) and large message support. |

### 10.2 Open Source Software Licences

The following open-source libraries are used in the platform. Their licences govern usage, distribution, and modification rights. All chosen libraries use permissive licences (MIT, Apache 2.0) that are compatible with commercial use.

| Library / Framework | Version | Licence | Usage & Notes |
|---|---|---|---|
| Next.js | 14.x | MIT | Frontend framework. MIT licence allows unrestricted commercial use. No restrictions. |
| FastAPI | 0.110+ | MIT | Backend API. MIT licence. No restrictions on commercial use. |
| LangChain | 0.2+ | MIT | LLM orchestration. MIT licence. Review LangChain terms if using LangSmith tracing (separate SaaS). |
| LangGraph | 0.1+ | MIT | AI workflow engine. MIT licence. No restrictions. |
| Pydantic v2 | 2.x | MIT | Data validation. MIT licence. No restrictions. |
| SQLAlchemy | 2.x | MIT | ORM. MIT licence. No restrictions. |
| Alembic | 1.x | MIT | DB migrations. MIT licence. No restrictions. |
| python-docx | 1.x | MIT | Word document generation. MIT licence. No restrictions. |
| openpyxl | 3.x | MIT | Excel generation. MIT licence. No restrictions. |
| PyMuPDF (fitz) | 1.x | **GNU AGPL v3 / Commercial** | ⚠️ **IMPORTANT:** PyMuPDF is AGPL-licensed. For commercial use without releasing source code, a commercial licence from Artifex must be purchased. Alternatively, use pdfplumber (MIT) for basic text extraction. |
| react-pdf (pdfjs-dist) | 7.x | Apache 2.0 | In-browser PDF viewer. Apache 2.0. No restrictions for commercial use. |
| Docling | 1.x | MIT | Document parsing. MIT licence from IBM. No restrictions. |
| Redis (client: redis-py) | 5.x | MIT | Caching client. MIT licence. Redis server itself: open source RSALv2 / SSPL (see 10.3). |
| python-jose | 3.x | MIT | JWT handling. MIT licence. No restrictions. |
| WeasyPrint / ReportLab | Various | BSD / BSD | PDF generation. BSD licences allow commercial use. No restrictions. |
| TanStack Query | 5.x | MIT | Data fetching on frontend. MIT licence. No restrictions. |
| shadcn/ui | Latest | MIT | UI components. MIT licence. No restrictions. |
| Tailwind CSS | 3.x | MIT | Styling framework. MIT licence. No restrictions. |
| MSAL.js | 3.x | MIT | Microsoft auth library. MIT licence. Official Microsoft library. |

### 10.3 Infrastructure Software Licences

| Software | Licence | Notes for Commercial Use |
|---|---|---|
| PostgreSQL 15 | PostgreSQL Licence (MIT-like) | Extremely permissive. Free for all commercial use. No restrictions. The PostgreSQL licence is one of the most permissive open source licences. |
| Redis (self-hosted) | RSALv2 / SSPL | ⚠️ Redis 7.4+ is licensed under RSALv2 / SSPL — not OSI-approved open source. For internal enterprise use (not SaaS), this is generally acceptable. Recommend using Redis 7.2 (BSD licence) or Valkey (Linux Foundation fork, BSD licence) to avoid licence concerns. |
| Docker Engine | Apache 2.0 | Docker Engine is open source under Apache 2.0. Docker Desktop requires a paid licence for companies with >250 employees or >$10M revenue. As a mid-size company, verify eligibility. Alternatively, use Podman (Apache 2.0, no fee). |
| Qdrant (Vector DB alternative) | Apache 2.0 | If using Qdrant instead of Azure AI Search for self-hosted vector storage: Apache 2.0 licence. Fully permissive for commercial use. |
| ELK Stack (Elasticsearch) | SSPL / Elastic Licence | ⚠️ Elasticsearch 7.11+ uses SSPL and Elastic Licence 2.0. Not free for SaaS-like use. For internal deployment only, acceptable. Alternatively, use OpenSearch (Apache 2.0) — an AWS-maintained fork with no licence restrictions. |
| RabbitMQ (Queue alternative) | Mozilla Public Licence 2.0 | If using RabbitMQ instead of Azure Service Bus: MPL 2.0 allows commercial use with no source code disclosure requirement for proprietary applications using RabbitMQ as a library. |

### 10.4 AI Model Data & Privacy Obligations

Using AI APIs from Microsoft (Azure OpenAI) imposes specific data obligations that must be documented and accepted by ADQ Services:

| Obligation | Detail |
|---|---|
| Data Processing Agreement (DPA) | ADQ Services must execute a Data Processing Agreement with Microsoft Azure before processing any sensitive procurement or commercial data through Azure OpenAI. The DPA specifies that Microsoft does not use customer data to train models. |
| Data Residency Confirmation | Azure OpenAI must be provisioned in the India (Central or South) region. This must be confirmed at infrastructure setup to ensure all data stays within India per DPDP Act requirements. |
| Responsible AI Acceptance | Microsoft requires acceptance of Responsible AI terms before Azure OpenAI service is enabled. This is a one-time form submitted through the Azure portal. Typically takes 1–3 business days for approval. |
| Content Filtering Policy | Azure OpenAI applies default content filters. For tender documents, these filters are unlikely to trigger but should be tested. Custom filter policies can be configured for the organisation's use case. |
| Token Usage & Data Logging | By default, Azure OpenAI logs API calls for abuse monitoring for up to 30 days. If your tender documents are classified or sensitive, you may request a 'no logging' arrangement via Microsoft enterprise support. |

### 10.5 Recommended Actions Before Go-Live

| # | Action Required | Responsible Party | Timeline |
|---|---|---|---|
| 1 | Apply for Azure OpenAI service access (Responsible AI form) | IT / CTO | Before Phase 1 start — takes 1–3 business days |
| 2 | Execute Microsoft Azure Data Processing Agreement (DPA) | Legal / IT | Before Phase 1 start |
| 3 | Azure AD / Entra ID P1 licence for MFA conditional access | IT | Before Phase 1 start |
| 4 | Evaluate PyMuPDF commercial licence OR replace with pdfplumber | Development Team | Sprint 0 |
| 5 | Evaluate Docker Desktop licence OR migrate to Podman on dev machines | Development Team | Sprint 0 |
| 6 | Evaluate Redis version OR migrate to Valkey (BSD fork) | Development Team | Sprint 1 |
| 7 | Evaluate ELK Stack OR migrate to OpenSearch for log storage | Development Team | Sprint 1 |
| 8 | Document retention policy (8 years, Companies Act compliance) | Legal | Before Phase 2 |
| 9 | DPDP Act compliance assessment — identify personal data fields | Legal / DPO | Before Phase 2 |
| 10 | CERT-In incident response procedure documented and tested | IT / Security | Before Phase 2 go-live |
| 11 | Penetration test by certified vendor before Phase 2 production launch | IT / Security | End of Phase 2 |
| 12 | Microsoft Graph API admin consent grant for SharePoint integration | M365 Admin | Before Phase 2 |

---

## 11. Summary & Next Steps

### 11.1 What This Platform Will Deliver

| Capability | What ADQ Gets |
|---|---|
| AI Tender Extraction | Any tender PDF/Word uploaded → 25+ fields extracted in under 15 minutes with source reference and confidence score |
| Human Validation Workspace | Side-by-side reviewer workspace: document + extracted fields. Click-to-source highlighting. Full edit audit trail. |
| Auto-Generated Review Documents | Technical Review + Commercial Review auto-generated in ADQ's exact template format. Zero manual formatting. |
| Tender Repository | Searchable knowledge base of all processed tenders. Filters, full-text search, field comparison across tenders. |
| Compliance & Audit Trail | Every action logged. Every field edit traceable. CERT-In compliant 180-day log retention. DPDP Act aligned. |
| Secure Enterprise Access | Azure AD SSO + MFA. RBAC with four roles. All data in India region. TLS 1.3 everywhere. |
| Scalable & Maintainable | Microservices architecture. Dockerised deployment. CI/CD pipeline. No single point of failure. |

### 11.2 Recommended Next Steps

1. Schedule a 30-minute technical alignment call to review this document with ADQ's IT and procurement leads.
2. ADQ to share 2–3 sample tender documents (any real or anonymised tenders) so the extraction field schema can be validated before development begins.
3. ADQ IT team to initiate Azure OpenAI access request (Responsible AI form) — this can take 1–3 business days and is the only external dependency before Sprint 0.
4. Legal team to review Section 10 (Licences & Legal Obligations) and confirm compliance posture.
5. Agree on Phase 1 scope, sample fields to extract, and review document templates.
6. Sign statement of work and NDA. Agree payment milestone structure aligned to phase delivery.
7. Sprint 0 kickoff: architecture deep-dive, environment setup, and sample tender testing.

---

*Prepared by: Aditya & Team — AI Engineering*
*Contact: arjun.dutta@adqservices.com*

---

> This document is the intellectual property of the development team. All architecture diagrams, technical specifications, and delivery plans are original work prepared exclusively for ADQ Services. This document does not constitute a legally binding agreement. A formal Statement of Work will be prepared after mutual agreement on scope and terms.
