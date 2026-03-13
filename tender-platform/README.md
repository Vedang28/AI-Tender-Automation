# AI Tender Automation Platform — Phase 1

Upload a 300-page government tender PDF → 25 structured fields extracted with AI → side-by-side validation workspace → Excel export. All in **≤15 minutes**.

**Stack:** 100% free & open-source — Ollama + Groq, ChromaDB, MinIO, Keycloak, Tesseract, PostgreSQL, Redis, FastAPI, Next.js 14.

---

## Quick Start

### Prerequisites
- Docker Desktop (or Docker Engine + Docker Compose v2)
- ~20 GB free disk space (Docker images + Ollama models)
- Python 3.11+ and Node.js 20+ (for local development without Docker)
- Free Groq API key: [console.groq.com](https://console.groq.com) (no credit card)
- Tesseract OCR: `sudo apt-get install tesseract-ocr poppler-utils` (Linux) or `brew install tesseract poppler` (macOS)

### 1. Clone & Configure
```bash
git clone <repo-url> tender-platform
cd tender-platform
cp .env.example .env
# Edit .env — add your GROQ_API_KEY
```

### 2. Start Infrastructure
```bash
cd infra
docker compose up -d
```

**Services after startup:**

| Service | URL | Credentials |
|---|---|---|
| Frontend | http://localhost:3000 | Login via Keycloak |
| Backend API | http://localhost:8001 | JWT required |
| API Docs | http://localhost:8001/docs | — |
| Keycloak Admin | http://localhost:8080 | admin / admin123 |
| MinIO Console | http://localhost:9001 | minioadmin / minioadmin123 |
| ChromaDB | http://localhost:8000 | — |
| PostgreSQL | localhost:5432 | tender_user / tender_pass |

### 3. Pull Ollama Models
```bash
docker exec -it infra-ollama-1 ollama pull llama3.1:8b
docker exec -it infra-ollama-1 ollama pull nomic-embed-text
```

### 4. Run Database Migrations
```bash
cd tender-platform
pip install -r backend/requirements.txt
DATABASE_URL_SYNC=postgresql://tender_user:tender_pass@localhost:5432/tender_platform \
  alembic upgrade head
```

### 5. Test Users (Keycloak)
| Email | Password | Role |
|---|---|---|
| admin@adq.test | Admin@123 | admin |
| manager@adq.test | Manager@123 | manager |
| reviewer@adq.test | Reviewer@123 | reviewer |
| viewer@adq.test | Viewer@123 | viewer |

---

## Project Structure

```
tender-platform/
├── frontend/         # Next.js 14 (App Router, TypeScript, Tailwind, shadcn/ui)
├── backend/          # Python FastAPI REST API
├── ai/               # OCR + AI extraction workers
│   ├── ingestion/    # OCR engine (Tesseract + pdfplumber)
│   ├── extraction/   # RAG pipeline (ChromaDB + Ollama + LangChain)
│   ├── prompts/      # Jinja2 extraction prompt templates
│   └── workers/      # Redis Streams consumers (async)
├── infra/            # Docker Compose + service configs
├── migrations/       # Alembic database migrations
└── .github/          # GitHub Actions CI/CD
```

---

## Development (without Docker)

**Backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

**AI Workers:**
```bash
cd ai
pip install -r requirements.txt
python workers/ocr_worker.py        # Terminal 1
python workers/extraction_worker.py # Terminal 2
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev  # http://localhost:3000
```

---

## Phase 1 — 12 Acceptance Criteria

| # | Criterion | Target |
|---|---|---|
| AC-01 | 300-page scanned tender → 25 fields extracted | ≤ 15 min |
| AC-02 | Extraction accuracy on 3 real tenders | ≥ 85% correct |
| AC-03 | Every field has source_page + source_text | 100% |
| AC-04 | Click field → PDF scrolls to source page | All fields |
| AC-05 | Confidence < 70% → red badge + NEEDS_REVIEW | All flagged |
| AC-06 | Field edit creates immutable audit log entry | All edits logged |
| AC-07 | UPDATE audit_log blocked at DB level | Permission denied |
| AC-08 | Keycloak login works; unauth returns 401 | ✓ |
| AC-09 | Viewer role blocked from editing fields | 403 returned |
| AC-10 | Excel export with all 25 fields + formatting | ✓ |
| AC-11 | Processing failure retries 3× then FAILED | ✓ |
| AC-12 | 3 concurrent tenders process correctly | No cross-contamination |
