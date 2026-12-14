# PeopleOps AI

An HR policy assistant for **Meridian Financial Technologies**, a fictional company.
Employees can ask questions, inspect cited sources and retrieve their own synthetic
leave balances. HR administrators can upload, approve and index policy revisions,
then inspect pipeline and evaluation results.

![PeopleOps employee assistant](docs/screenshots/assistant.png)

**Status:** working local vertical slice, tested with Docker Compose and PostgreSQL.
The full enterprise brief is not complete. See [PROGRESS.md](PROGRESS.md) for verified
work and [known limitations](docs/limitations.md) before evaluating deployment suitability.
All employee records and policy entitlements are fictional, not employment-law guidance.

## Run locally

Requires Docker Desktop (Linux containers). Copy `.env.example` to `.env` and set
`DEMO_PASSWORD` to a password of at least 12 characters. Set `POSTGRES_PASSWORD` to a
random alphanumeric value (URL-special characters require encoding).

```sh
docker compose up --build
```

Open **http://localhost:3000**. API documentation: **http://localhost:8000/docs**.
The initialization service applies migrations and seeds 10,000 employees, 25
departments, five offices, 50 policies, 50,000 leave records and 500 benchmark rows.
The initial build can take several minutes. Ports bind to loopback only.

| Account | Role |
| --- | --- |
| `employee@meridian.example` | Employee |
| `hr_admin@meridian.example` | HR administrator |
| `system_admin@meridian.example` | System administrator |

All three accounts use your locally configured `DEMO_PASSWORD`. Credentials are
never committed. If you change this variable after seeding, existing password
hashes do not change. Preserve volumes unless you intentionally want to erase data.

## What works

- Argon2 passwords, short-lived opaque sessions, refresh rotation and revocation.
- Backend role, jurisdiction, employment-type and department policy filters.
- PDF, DOCX, Markdown, text, CSV and JSON extraction with source locations.
- Draft → approval → indexing publication lifecycle, quarantine and idempotent ingestion.
- PostgreSQL full-text and pgvector retrieval, reciprocal rank fusion and lexical reranking.
- Exact source extracts with validated citations and permission-checked downloads.
- Conversation ownership, deletion, feedback and private leave-balance tools.
- Eight read-only tools through the official MCP SDK and stdio transport.
- Database-backed evaluation results, regression comparison and scheduler reports.
- Next.js employee and administrative views backed by API data.

The default mode is **offline extractive retrieval**. Its vectors are lexical
feature hashes, not semantic embeddings. OpenAI-compatible, Azure OpenAI and Ollama
client configuration is available, but live-provider quality has not been verified.
External generation selects verbatim evidence quotes; it does not yet synthesize
free-form multi-document guidance.

## Architecture

```mermaid
flowchart LR
    U[Employee / HR] --> F[Next.js]
    F --> A[FastAPI + revocable sessions]
    A --> S[Shared authorization]
    S --> R[Hybrid retrieval + source validation]
    S --> T[Read-only HR tools]
    M[MCP stdio client] --> S
    R --> DB[(PostgreSQL + pgvector)]
    T --> DB
    D[Uploaded documents] --> I[Approve / extract / quarantine / chunk]
    I --> DB
    W[Scheduled worker] --> I
    W --> E[Evaluation + reports]
    E --> DB
```

Python 3.12, FastAPI, SQLAlchemy, Alembic, PostgreSQL 17/pgvector, Next.js 16,
React 19, TypeScript, Recharts and MCP SDK 2.3. Exact Python dependencies are in
`requirements.lock`; JavaScript dependencies are in `frontend/package-lock.json`.
Redis is included in Compose but is not yet used by the application.

## Development and verification

```sh
python -m venv .venv
# Activate .venv using your shell's activation command.
pip install -r requirements.lock
alembic upgrade head
# Set DEMO_PASSWORD in your shell before this command.
python -m data.generate --employees 10000 --leave-records 50000 --seed 42
uvicorn backend.app.main:app --reload
```

In a second terminal, run `npm ci` and `npm run dev` from `frontend/`.
SQLite is the default outside Compose. For PostgreSQL, configure `DATABASE_URL`.

```sh
pytest -q
ruff check backend pipelines evaluations data
mypy backend/app pipelines evaluations data
python scripts/smoke.py      # running Compose required
python scripts/mcp_smoke.py  # running Compose required
python scripts/load_test.py  # small local load only
cd frontend
npm run build
npx playwright install chromium
npx playwright test
```

The browser test reads the local `.env` password. Use only disposable synthetic
accounts. It writes a screenshot to `docs/screenshots/assistant.png`.

## Documentation

- [Architecture and decisions](docs/architecture.md)
- [Database schema](docs/database-schema.md)
- [RAG pipeline](docs/rag-pipeline.md)
- [MCP server](docs/mcp-server.md)
- [Data engineering](docs/data-engineering.md)
- [Evaluation methodology](docs/evaluation-framework.md)
- [Measured benchmark results](docs/benchmark-results.md)
- [Security model](docs/security.md)
- [Deployment](docs/deployment.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Known limitations and remaining work](docs/limitations.md)

GitHub Actions checks Python lint/types/tests, frontend build, dependency scans,
container startup, API smoke and browser flow. Azure Bicep is an undeployed starting
configuration for existing infrastructure; it is not a complete cloud deployment.
