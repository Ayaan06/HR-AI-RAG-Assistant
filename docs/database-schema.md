# Database schema

`backend/app/models.py` is the typed schema. `alembic upgrade head` creates the
initial schema and pgvector extension. PostgreSQL full-text search uses an English
GIN expression index on chunk text. Vector distance is exact cosine search; no ANN
index is configured for this small corpus.

| Domain | Tables and relationships |
| --- | --- |
| Identity | roles → permissions; departments/offices → employees → users |
| Sessions | users → auth_sessions; SHA-256 hashes of random access/refresh tokens |
| Policies | policies → policy_versions → policy_chunks → policy_embeddings |
| Conversations | users → conversations → messages → message_citations / feedback |
| Employee records | employees → employee_leave_balances / leave_records |
| Ingestion | policy_versions → ingestion_jobs → data_quality_results |
| Evaluation | evaluation_datasets; evaluation_runs → evaluation_results |
| Governance | audit_logs, model_versions, prompt_versions |

Policy/version, chunk ordinal, embedding model and user/message feedback pairs have
unique constraints. Foreign keys enforce relationships. Conversation deletion
cascades to messages, feedback and citation joins. SQLite tests enable foreign keys.
The model/prompt registry tables are defined but not yet populated by configuration
management. Permissions are seeded but endpoint enforcement currently uses explicit
role checks rather than editable permission assignments.

Initial migration imports ORM metadata. Before releasing schema evolution, freeze
its DDL and add explicit versioned migrations rather than editing historical models.
