# CarveRecover

A forensic file-carving and deleted-file recovery tool. Analysts upload a
disk image, run a byte-signature scan, review recovered candidates, and
download a report.

This repository contains both halves of the project:

- **`src/`** — React + Vite + Tailwind frontend
- **`backend/`** — Python carving engine, FastAPI service, SQLAlchemy models,
  Alembic migrations, and tests

---

## Prerequisites

| Tool | Version | Used for |
|---|---|---|
| Node.js + npm | 18+ | Frontend |
| Python | 3.10+ | Backend |
| PostgreSQL | 14+ | Backend database |
| Git | any | Clone the repo |

---

## Quick start — mock mode (no backend)

If you only want to see the UI, the frontend ships with mock fixtures that
simulate a scan without any backend.

```bash
# From the repo root
npm install
VITE_USE_MOCK=true npm run dev
```

Open http://localhost:5173. The Scan, Results, Diagrams, and Tests pages all
work against static fixtures. No PostgreSQL, no Python, no network calls.

---

## Full stack — frontend + backend + database

Run these in order. Each step assumes the previous one succeeded.

### 1. Clone and install frontend dependencies

```bash
git clone https://github.com/hammad-013/CarveRecover.git
cd CarveRecover
npm install
```

### 2. Create the PostgreSQL role and database

Log in as the admin user (usually `postgres`):

```bash
sudo -u postgres psql
```

Then run:

```sql
CREATE USER carve WITH PASSWORD 'carve';
CREATE DATABASE carverecover OWNER carve;
\q
```

> These are development credentials. Use a stronger password and never commit
> a real `.env` in any shared setup.

### 3. Set up the backend virtual environment

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Point the backend at PostgreSQL

**bash:**
```bash
export CARVE_DATABASE_URL="postgresql+psycopg://carve:carve@localhost:5432/carverecover"
```

**PowerShell:**
```powershell
$env:CARVE_DATABASE_URL="postgresql+psycopg://carve:carve@localhost:5432/carverecover"
```

Every setting has a default in `backend/app/config.py`. To override any of
them, copy `backend/.env.example` to `backend/.env` and edit.

### 5. Run the database migrations

```bash
alembic upgrade head
```

This creates the five tables (`evidence_images`, `scans`, `candidates`,
`recovered_files`, `audit_log`) plus Alembic's `alembic_version` bookkeeping
table.

### 6. Start the API server

```bash
uvicorn app.main:create_app --factory --reload
```

The API runs at http://localhost:8000.

### 7. Start the frontend against the real backend

Open a **second terminal**, go back to the repo root, and run:

```bash
cd ..    # leave backend/
VITE_USE_MOCK=false npm run dev
```

**Windows PowerShell:**
```powershell
$env:VITE_USE_MOCK="false"; npm run dev
```

Open http://localhost:5173. The UI now talks to the real FastAPI service on
port 8000, which writes to PostgreSQL.

---

## How the pieces connect

```
Browser  ──HTTP──>  Vite dev server (5173)
                       │
                       │ /api/* proxied to :8000
                       ▼
                  FastAPI (8000)  ──SQLAlchemy──>  PostgreSQL
                       │
                       ▼
                carving engine (backend/engine/)
```
