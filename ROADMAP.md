# PeopleOps AI roadmap

The authoritative requirements are in [the project brief](docs/project-brief.md).
Commit and push each verified milestone to origin/main. Never commit credentials,
runtime databases, or private data. Use fictional Meridian data exclusively.

1. Foundation: typed backend, relational schema, migrations, seed generator.
2. Secure vertical slice: authentication, scoped policies, ingestion, retrieval,
   grounded extractive responses, citations, conversation ownership, feedback.
3. Providers and tools: configurable embeddings and LLMs, hybrid PostgreSQL
   retrieval, standalone authenticated MCP server.
4. Employee and administrator frontend: policy lifecycle, pipeline and evaluation
   views driven by backend data.
5. Evaluation: deterministic benchmark, safety tests, run provenance, regression
   checks, reports and scheduled jobs.
6. Delivery: Docker Compose, CI, Azure configuration, observability, documentation,
   browser/integration/load verification.

Each milestone can span multiple commits. Advanced capabilities remain explicitly
pending until tested. Local offline extractive mode must be identified as such;
it is not evidence of live LLM quality. No paid cloud resources will be provisioned.
