# ProcureAI — Intelligent Procurement for Railway Manufacturing

Enterprise full-stack procurement, RFQ automation, AI quotation extraction, technical compliance, Decimal landed cost comparison, and explainable vendor ranking platform built for **TechTriad Hackathon, Kshitij 2027**.

## Demo Accounts (Development Mode)
Default password for all demo accounts: `ProcureAI@2027`

| Role | Email |
|------|-------|
| Super Admin | `admin@procureai.rail` |
| Procurement Officer | `officer@procureai.rail` |
| Technical Evaluator | `tech@procureai.rail` |
| Finance Officer | `finance@procureai.rail` |
| Procurement Manager | `manager@procureai.rail` |
| Vendor Portal (Kalinga Steels) | `vendor@kalingasteel.in` |
| Auditor | `auditor@procureai.rail` |

## Local Quick Start (Without Docker)
### 1. Backend (FastAPI + SQLite + Auto-Seed)
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend (Next.js 15 App Router)
```powershell
cd frontend
npm run dev
```
Open `http://127.0.0.1:3000`.

## Full Stack Deployment (Docker Compose)
```bash
docker compose up --build
```
Starts PostgreSQL 16 + `pgvector`, Redis, MinIO, FastAPI backend, Celery worker, and Next.js frontend.

## Verification
```powershell
# Backend tests & lint
cd backend
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\pytest.exe -v

# Frontend checks & build
cd frontend
npm run typecheck
npm run lint
npm run build
```
