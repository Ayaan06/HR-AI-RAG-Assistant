# Troubleshooting

- Docker daemon unavailable: start Docker Desktop and select Linux containers.
- Compose requests passwords: copy `.env.example` to `.env`, set both required
  passwords, and keep `.env` out of Git. Existing seeded passwords are not reset
  when you change the environment file.
- Blank policy library: inspect `docker compose logs init` and pipeline status.
  A policy needs approval and successful indexing before employees can see it.
- Login proxy fails: rebuild the frontend after changing `BACKEND_URL`; rewrites
  are built into the Next.js output.
- Session expired: sign in again. The API supports refresh rotation but automatic
  browser refresh is not yet wired up.
- PDF quarantined with insufficient text: scanned PDFs require OCR; the optional
  OCR fallback is not implemented, so use a text-based PDF or another supported format.
- External provider unavailable: check URL, model name, dimensions and credentials.
  Live providers are not needed for the default extractive demonstration.
- Unit tests pass but PostgreSQL fails: run `python scripts/smoke.py`; SQLite does
  not exercise PostgreSQL full-text operators or pgvector types.
- Reports: `docker compose exec backend python -c "from pipelines.worker import execute; execute('report')"`.
- Inspect local services: `docker compose ps` and `docker compose logs --tail 100`.
  Avoid sharing logs containing personal data after adapting this demo to real use.
