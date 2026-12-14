# Architecture decisions

Use a Python 3.12 FastAPI service, SQLAlchemy 2.x persistence and Next.js frontend.
PostgreSQL/pgvector is the deployment database; SQLite supports fast isolated
unit tests and a lightweight development mode. Database-dependent search paths
must have separate integration verification.

Authorization is enforced by shared backend policy predicates before retrieval,
document reads and tool execution. Sessions are revocable. Tool identity is
derived from authenticated context, never model-selected employee IDs.

Offline mode returns cited extracts. Configured external providers may synthesize
responses with strictly validated source identifiers; unsupported answers abstain.
Local mode quality must not be described as semantic embedding performance.

Uploaded content is untrusted. Approval and successful indexing are separate
requirements for publication. Current versions are selected by effective dates.

Dependency references checked during implementation:
- https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
- https://docs.sqlalchemy.org/en/20/intro.html
- https://nextjs.org/docs/app/getting-started/installation
- https://github.com/modelcontextprotocol/python-sdk
