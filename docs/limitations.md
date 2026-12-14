# Remaining work against the enterprise brief

The working slice is not the full definition of done. These requirements remain
unimplemented or unverified, rather than being represented as completed:

- Live semantic embeddings and live LLM-provider verification; synthesis beyond
  exact quotes; robust follow-up resolution, conflicts and token budgeting.
- Safe embedding-index migration, cross-document persistent embedding cache,
  semantic reranker and retrieval ablation experiments.
- Historical fixture versions, richer policy facts and all benchmark categories;
  human-reviewed independent held-out set, LLM judges and RAGAS integration.
- OCR, REST-source connectors, Azure Blob storage and robust document scanning.
- Production Airflow environment, durable Redis queues, distributed retries and
  fully tested multi-worker concurrency guarantees.
- Rich intelligence reports, full drift detection, token/cost accounting and
  OpenTelemetry exporters/stage-level spans and operational dashboards.
- Complete user/role/provider/retrieval management UI, Entra authentication,
  browser refresh handling and production-grade audit/privacy controls.
- Tailwind and shadcn/ui integration; frontend currently uses custom CSS and
  accessible native controls, with Recharts for measured evaluation data.
- Full Azure infrastructure, deployment and cloud validation; no paid resources
  have been created. Bicep is a partial starting configuration.
- Comprehensive performance/security suite and independent readiness review.

Tests demonstrate specific behavior on synthetic fixtures. They do not establish
enterprise production readiness or the brief's proposed quality targets.
