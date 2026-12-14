# Data engineering

`python -m data.generate --seed 42` generates a repeatable synthetic population.
IDs, employee attributes, leave records and policy text are deterministic. Password
hashes use random salts; DOCX archive metadata need not be byte-identical across
runs. This distinction matters when comparing generated file checksums.

Bronze stores originals under `runtime/documents/bronze`; silver stores normalized
text under `silver`; gold is the relational chunk/vector index. PDF extraction
preserves page numbers. DOCX extracts paragraphs and tables. Text formats retain
section headings. Chunk defaults are 380 words with 75 overlap, an approximation
to the brief's token targets, not a tokenizer-based limit.

Uploads start as drafts. Approval alone does not expose content: successful indexing
is also required. Ingestion verifies SHA-256 and size, rejects insufficient text,
flags simple PII patterns and suspicious instructions, and quarantines failed input.
PostgreSQL locks the version during ingestion. A successfully indexed version is
not indexed twice. Metrics and quality findings are stored per job.

The worker scans approved unindexed versions every five minutes, evaluates nightly,
generates a weekly aggregate report, and deletes old conversations according to
retention. Reports are JSON, escaped HTML and CSV in `runtime/reports`.
Local scheduler uses one instance per job. A PostgreSQL advisory lock serializes
jobs; additional distributed orchestration hardening remains before multiple workers.

Optional Airflow 3 DAG source is included but not installed or tested. OCR,
REST-source ingestion, durable retry queues, Azure Blob storage, paragraph-aware
tokenization, model-version reindexing and comprehensive PII detection remain open.
