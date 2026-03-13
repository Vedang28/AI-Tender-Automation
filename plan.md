# Phase 1 Build — AI Tender Automation Platform

> **Status:** All tasks for Phase 1 have been fully completed.

## Sprint 0: Project Setup & Infrastructure
- [x] 0.1 Initialise monorepo structure (frontend/, backend/, ai/, infra/, migrations/)
- [x] 0.2 Create root .gitignore, README.md, .env.example
- [x] 0.3 Create infra/docker-compose.yml (PostgreSQL, Redis, MinIO, Keycloak, ChromaDB, Ollama, backend, frontend, workers)
- [x] 0.4 Create database schema migration (001_initial_schema.py) with all 6 tables
- [x] 0.5 Set up Alembic and SQLAlchemy models
- [x] 0.6 Create Keycloak realm config (infra/keycloak/tender-realm.json)
- [x] 0.7 Create MinIO bucket init script
- [x] 0.8 Create backend Dockerfile + requirements.txt
- [x] 0.9 Create AI workers Dockerfile + requirements.txt
- [x] 0.10 Create frontend Dockerfile

## Sprint 1: Document Ingestion + OCR
- [x] 1.1 FastAPI app entry point (main.py, CORS, health endpoints)
- [x] 1.2 SQLAlchemy models (users, tenders, tender_documents, extracted_fields, audit_log, exports)
- [x] 1.3 Pydantic schemas
- [x] 1.4 Auth middleware (Keycloak JWT validation, RBAC)
- [x] 1.5 Documents router (POST /upload, GET /status)
- [x] 1.6 MinIO storage service
- [x] 1.7 OCR Engine (pdfplumber + Tesseract + pdf2image)
- [x] 1.8 OCR Worker (Redis Streams consumer)

## Sprint 2: AI Extraction Pipeline
- [x] 2.1 Document Chunker (LangChain RecursiveCharacterTextSplitter)
- [x] 2.2 Embedder (nomic-embed-text via Ollama)
- [x] 2.3 Vector Store (ChromaDB)
- [x] 2.4 Extraction prompt template (Jinja2)
- [x] 2.5 LLM Caller (Ollama primary, Groq fallback)
- [x] 2.6 Field Extractor (RAG pipeline for all 25 fields)
- [x] 2.7 Confidence Scoring engine
- [x] 2.8 Extraction Worker (Redis Streams consumer)
- [x] 2.9 Fields router (GET/PUT /tenders/{id}/fields, audit log)

## Sprint 3: Validation Workspace UI
- [x] 3.1 Next.js 14 app scaffold (App Router, TypeScript, Tailwind, shadcn/ui)
- [x] 3.2 Keycloak auth (PKCE flow, token in memory)
- [x] 3.3 API client (axios + TanStack Query)
- [x] 3.4 Dashboard page (upload zone + tender list)
- [x] 3.5 Validation Workspace page (side-by-side PDF + fields)
- [x] 3.6 Field card component (confidence badges, edit, source click)
- [x] 3.7 PDF viewer with page scroll-to support
- [x] 3.8 Excel export button + download

## Sprint 4: Export, Hardening & CI/CD
- [x] 4.1 Excel export endpoint (openpyxl, presigned MinIO URL)
- [x] 4.2 Error handling + retry logic in workers
- [x] 4.3 GitHub Actions CI/CD workflow
- [x] 4.4 Health check endpoints
