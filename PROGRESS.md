# Implementation progress

## Repository inspection

- Empty repository on main; origin is Ayaan06/HR-AI-RAG-Assistant.
- Python 3.12, Node, npm, and Docker CLI are installed.
- Docker daemon is not running; container integration verification is pending.
- Read the full project requirements; saved an unmodified copy in docs.
- Consulted official FastAPI, SQLAlchemy, Next.js and MCP documentation.

## Current milestone

Foundation implemented: relational schema, initial Alembic migration, revocable
opaque sessions with Argon2 hashing, shared policy scope predicates, document
extraction/chunking/quarantine, and deterministic synthetic dataset generator.

Verification: `python -m pytest -q` — 2 passed; `pip check` — no broken requirements.
SQLite migration executed successfully. Docker Desktop is now available.
PostgreSQL, full seeded dataset, API and provider integration verification remain pending.

Dependency installation completed and exact versions are captured in requirements.lock.
MCP 2.x renamed FastMCP to MCPServer; implementation will use the installed API.

## Secure API milestone

- Implemented authenticated chat, policy library, upload/approve/index/archive,
  source downloads, conversations, feedback, and read-only employee tools.
- Scope predicates apply to retrieval and citation reads. Prior conversation
  excerpts are withdrawn when the underlying version is no longer accessible.
- Offline retrieval uses lexical feature hashing, RRF and lexical reranking.
  External provider mode selects validated verbatim quotes, not free-form claims.
- Verification: seven pytest tests passed, including policy replacement,
  cross-user access denial, quarantine and refresh rotation.
- Remaining: PostgreSQL integration and external provider checks; current tests
  use SQLite and synthetic policies.

## Verification policy

Record actual commands and outcomes here. Do not represent configuration as a
verified deployment or synthetic benchmarks as enterprise readiness.
