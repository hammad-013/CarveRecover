# CarveRecover

A forensic file-carving and deleted-file recovery tool. Analysts upload a
disk image, run a byte-signature scan, review recovered candidates, and
download a report.

This repository contains both halves of the project:

- **`src/`** — React
- **`backend/`** — Python carving engine, FastAPI service, SQLAlchemy models,
  Alembic migrations, and tests

---

## Setup (Docker)

You need [Docker](https://docs.docker.com/get-docker/) with Docker Compose, and Git.

```bash
git clone https://github.com/hammad-013/CarveRecover.git
cd CarveRecover
docker compose up --build
```

Open **http://localhost:8080** and create an account.

This starts two containers: the app (React frontend and FastAPI backend) and
its own PostgreSQL database. Database migrations run automatically.

### Change the port or database password

```bash
CARVE_PORT=9000 POSTGRES_PASSWORD=mysecret docker compose up --build -d
```

**Windows PowerShell:**

```powershell
$env:CARVE_PORT="9000"; $env:POSTGRES_PASSWORD="mysecret"; docker compose up --build -d
```

Set the password before the first start. An existing database volume keeps its
original password. If you change the port, also set
`CARVE_CORS_ORIGIN=http://localhost:9000`.

### Logs and shutdown

```bash
docker compose logs -f app   # follow the application logs
docker compose down          # stop; uploaded evidence and data are kept
docker compose down -v       # stop and permanently delete all data
```

---

## How the pieces connect

![Architecture: the React frontend calls the FastAPI backend over REST; the backend invokes the carving engine, reads evidence storage and saves metadata to PostgreSQL](docs/architecture.png)
