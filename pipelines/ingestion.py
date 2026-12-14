import hashlib
import json
import re
import unicodedata
from pathlib import Path
from time import perf_counter

from docx import Document
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models import DataQualityResult, IngestionJob, PolicyChunk, PolicyEmbedding, PolicyVersion
from backend.app.providers import embed
from backend.app.security import INJECTION, PII

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt", ".csv", ".json"}


def extract(path: Path) -> list[tuple[int | None, str]]:
    suffix = path.suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file format")
    if suffix == ".pdf":
        return [(i + 1, page.extract_text() or "") for i, page in enumerate(PdfReader(path).pages)]
    if suffix == ".docx":
        doc = Document(str(path))
        text = "\n".join(p.text for p in doc.paragraphs)
        text += "\n" + "\n".join(" | ".join(c.text for c in r.cells) for t in doc.tables for r in t.rows)
        return [(None, text)]
    text = path.read_text(encoding="utf-8-sig")
    if suffix == ".json":
        text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
    return [(None, text)]


def clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()).strip()


def chunk_text(pages: list[tuple[int | None, str]], size: int = 380, overlap: int = 75):
    if size <= overlap or overlap < 0:
        raise ValueError("Chunk size must exceed nonnegative overlap")
    seen = set()
    for page, text in pages:
        section = "Policy"
        for part in re.split(r"(?m)^(?=#{1,6} )", clean(text)):
            lines = part.splitlines()
            if lines and lines[0].startswith("#"):
                section = lines[0].lstrip("# ")[:200]
            words = part.split()
            for start in range(0, len(words), size - overlap):
                content = " ".join(words[start:start + size])
                if content and content not in seen:
                    seen.add(content)
                    yield page, section, content
                if start + size >= len(words):
                    break


def ingest(db: Session, version: PolicyVersion) -> IngestionJob:
    started = perf_counter()
    # Lock the policy version to serialize concurrent ingestion on PostgreSQL.
    locked_version = db.scalar(select(PolicyVersion).where(PolicyVersion.id == version.id).with_for_update())
    if locked_version is None:
        raise ValueError("Policy version no longer exists")
    version = locked_version
    if version.status != "approved":
        raise ValueError("Only approved policy versions may be indexed")
    job = IngestionJob(version_id=version.id, status="running")
    db.add(job)
    db.flush()
    if version.indexed:
        job.status = "duplicate"
        db.commit()
        return job
    try:
        path = Path(version.source_path)
        raw = path.read_bytes()
        if len(raw) > settings.max_upload_bytes or hashlib.sha256(raw).hexdigest() != version.checksum:
            raise ValueError("Document size or checksum validation failed")
        pages = extract(path)
        combined = "\n".join(text for _, text in pages)
        findings = []
        if len(combined.strip()) < 30:
            findings.append("Empty or insufficient text; scanned PDFs require OCR")
        if INJECTION.search(combined):
            findings.append("Suspicious instructions detected")
        if PII.search(combined):
            findings.append("Potential personal information detected")
        if findings:
            raise ValueError("; ".join(findings))
        chunks = list(chunk_text(pages, settings.chunk_words, settings.overlap_words))
        vectors = embed([text for _, _, text in chunks])
        # Save all chunks and embeddings atomically after provider success.
        for ordinal, ((page, section, text), vector) in enumerate(zip(chunks, vectors, strict=True)):
            chunk = PolicyChunk(version_id=version.id, ordinal=ordinal, section=section, page=page, text=text)
            db.add(chunk)
            db.flush()
            db.add(PolicyEmbedding(chunk_id=chunk.id, model=settings.embedding_model, vector=vector))
        silver = Path(settings.storage_path) / "silver"
        silver.mkdir(parents=True, exist_ok=True)
        (silver / f"{version.id}.txt").write_text(clean(combined), encoding="utf-8")
        version.indexed = True
        job.status, job.chunks = "succeeded", len(chunks)
        db.add(DataQualityResult(job_id=job.id, passed=True, findings=[]))
    except (ValueError, OSError) as exc:
        version.status = "quarantined"
        job.status, job.error = "failed", str(exc)[:300]
        db.add(DataQualityResult(job_id=job.id, passed=False, findings=[job.error]))
    job.duration_ms = (perf_counter() - started) * 1000
    db.commit()
    return job
