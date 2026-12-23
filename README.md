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
npm run dev:mock
```

Open http://localhost:5173. The Scan, Results and Diagrams pages all work
against fixtures. No PostgreSQL, no Python, no network calls.

`npm run dev` (no env var) starts Vite in **real** mode and expects the
FastAPI server on port 8000. If it is down, the Scan page shows a warning and
falls back to the built-in type list instead of dead-ending with a 502.
Use `npm run dev:mock` / `npm run dev:api` to make the mode explicit.

Stress mode (mock only) renders a 100 MB image, 5000 candidates and 25,600
entropy values; the disk map buckets them into a bounded number of elements:

```bash
VITE_USE_MOCK=true VITE_STRESS=true npm run dev
```

---

## Quick start — Docker (one command)

Runs the built React frontend, FastAPI backend, Alembic migrations, and an
isolated PostgreSQL container without interfering with any local PostgreSQL on
port 5432 or local dev server on port 8000:

```bash
docker compose up --build
```

Open **http://localhost:8080**. To use a different host port or strong DB
password:

```bash
CARVE_PORT=9000 POSTGRES_PASSWORD=mysecret docker compose up --build -d
```

Stop and remove containers (volumes keep uploaded evidence and DB rows):

```bash
docker compose down
```

---

## Full stack — frontend + backend + database

Run these in order. Each step assumes the previous one succeeded.

### 1. Clone and install frontend dependencies

```bash
git clone https://github.com/hammad-013/CarveRecover.git
cd CarveRecover
npm install
```

### 2. Install and configure local PostgreSQL (no Docker)

CarveRecover connects to a local PostgreSQL instance on `localhost:5432` by default.
Docker is **not** required or touched.

**Arch / Archcraft:**
```bash
sudo pacman -S postgresql
sudo -u postgres initdb -D /var/lib/postgres/data
sudo systemctl enable --now postgresql
```

**Debian / Ubuntu:**
```bash
sudo apt install postgresql postgresql-contrib
sudo systemctl enable --now postgresql
```

Then log in as the admin user (usually `postgres`):

```bash
sudo -u postgres psql
```

And create the role and database:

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

Every setting has a default in `backend/app/config.py`. Both the API server and
Alembic automatically load `backend/.env` if present (without overriding existing
environment variables), so you can simply copy `backend/.env.example` to
`backend/.env` and edit it:

```bash
cp .env.example .env
```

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

---

## Visual components reference

All components live in `src/components/`, use only the design tokens in
`src/index.css`, and render every API string as text. Pure helpers live in
`src/lib/format.js` (`formatBytes`, `formatOffset`, `parseOffset`,
`hexToRows`) and `src/lib/visual.js` (`entropyToGray`, `summarizeEntropy`,
`bucketCandidates`). Check them without a browser:

```bash
npm run check-helpers
```

| Component | Props | What it renders |
|---|---|---|
| `DiskMap` | `candidates`, `imageSize`, `selectedId`, `onSelect(id)`, `bytesScanned?`, `showRejected`, `onToggleRejected?`, `rejectedTotal?` | Full-width 32 px bar. Candidates are bucketed to pixels (`bucketCandidates`) so 5000 candidates stay under ~600 DOM nodes. ResizeObserver-driven width, keyboard navigation (arrows/Home/End), pointer tooltip, click cycles within a merged bucket, scanning overlay while `bytesScanned < imageSize`, legend with per-status counts and a rejected toggle. |
| `EntropyStrip` | `values`, `blockSize`, `imageSize` | 12 px canvas strip scaled for devicePixelRatio; grayscale via `entropyToGray`; hover tooltip with the byte range and value; two muted summary lines from `summarizeEntropy`; "No entropy data" empty state. |
| `ProgressLine` | `progress`, `bytesScanned?`, `totalBytes?`, `status?`, `error?` | 2 px track with ink fill, `role=progressbar`, and a text line such as "41.2 MB of 100 MB scanned — finished". |
| `HexViewer` | `imageId`, `candidate?`, `imageSize?`, `offset?` | 16-byte-per-row hex + ASCII grid from `hexToRows`. Highlights the candidate's `header_length` bytes (tint plus 1 px underline). Offset input via `parseOffset` with an inline invalid message, Previous/Next 256 buttons clamped to the image, Go to start/end for the selected candidate, stale responses dropped via a sequence counter. |
| `HexGrid` | `rows`, `highlightStart?`, `highlightEnd?` | The table inside HexViewer; byte and ASCII cells render individually so the header highlight follows the bytes. |
| `StatusLabel` | `status` | 12 px colour square plus the status word — status is never colour alone. |
| `BlockDiagram` | none | Hand-written inline SVG system block diagram on `/diagrams`. |
| `PipelineDiagram` | none | Hand-written inline SVG seven-step carving workflow on `/diagrams`. |

Results page composition: ProgressLine, DiskMap and EntropyStrip share the
same width and left edge, followed by the candidate table and the candidate
hex viewer; one selected-candidate id keeps all views in sync.

