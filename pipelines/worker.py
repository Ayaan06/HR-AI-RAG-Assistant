import csv
import html
import json
from datetime import timedelta
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import delete, func, select, text

from backend.app.config import settings
from backend.app.db import engine
from sqlalchemy.orm import Session
from backend.app.models import (
    Conversation,
    EvaluationRun,
    Feedback,
    IngestionJob,
    Message,
    PolicyVersion,
    now,
)
from evaluations.runner import run_evaluation
from pipelines.ingestion import ingest


def report(db) -> dict:
    since = now() - timedelta(days=7)
    runs = db.scalar(select(EvaluationRun).order_by(EvaluationRun.created_at.desc()))
    return {"period_start": since.isoformat(), "generated_at": now().isoformat(),
            "questions": db.scalar(select(func.count()).select_from(Message).where(Message.created_at >= since)),
            "helpful_feedback": db.scalar(select(func.count()).select_from(Feedback).where(Feedback.helpful.is_(True))),
            "failed_ingestions": db.scalar(select(func.count()).select_from(IngestionJob).where(IngestionJob.status == "failed")),
            "latest_evaluation": runs.metrics if runs else None}


def execute(kind: str):
    # Keep one physical connection for the session-level advisory lock across commits.
    with engine.connect() as connection, Session(bind=connection, expire_on_commit=False) as db:
        locked = False
        if db.get_bind().dialect.name == "postgresql":
            locked = bool(db.scalar(text("SELECT pg_try_advisory_lock(739102)")))
            if not locked:
                return
        try:
            if kind == "ingestion":
                versions = list(db.scalars(select(PolicyVersion).where(PolicyVersion.status == "approved",
                                           PolicyVersion.indexed.is_(False))))
                for version in versions:
                    ingest(db, version)
            elif kind == "evaluation":
                run_evaluation(db)
            elif kind == "report":
                payload = report(db)
                root = Path("runtime/reports")
                root.mkdir(parents=True, exist_ok=True)
                key = now().strftime("%G-W%V")
                (root / f"{key}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
                (root / f"{key}.html").write_text("<!doctype html><title>PeopleOps weekly report</title>"
                    "<h1>PeopleOps weekly intelligence report</h1><pre>" + html.escape(json.dumps(payload, indent=2)) + "</pre>", encoding="utf-8")
                with (root / f"{key}.csv").open("w", newline="", encoding="utf-8") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["metric", "value"])
                    writer.writerows(payload.items())
            elif kind == "retention":
                db.execute(delete(Conversation).where(Conversation.created_at < now() - timedelta(days=settings.retention_days)))
                db.commit()
            else:
                raise ValueError("Unknown job")
        finally:
            if locked:
                db.execute(text("SELECT pg_advisory_unlock(739102)"))


if __name__ == "__main__":
    scheduler = BlockingScheduler(timezone="UTC", job_defaults={"max_instances": 1, "coalesce": True, "misfire_grace_time": 3600})
    scheduler.add_job(execute, "interval", minutes=5, args=["ingestion"], id="ingestion")
    scheduler.add_job(execute, "cron", hour=3, args=["evaluation"], id="evaluation")
    scheduler.add_job(execute, "cron", day_of_week="mon", hour=4, args=["report"], id="weekly-report")
    scheduler.add_job(execute, "cron", hour=5, args=["retention"], id="retention")
    scheduler.start()
