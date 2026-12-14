import math
import platform
import statistics
import subprocess
from time import perf_counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models import EvaluationDataset, EvaluationResult, EvaluationRun, PolicyVersion, User
from backend.app.rag import answer


def retrieval_metrics(expected: list[str], retrieved: list[str], k: int = 5) -> dict[str, float]:
    ranked = list(dict.fromkeys(retrieved))[:k]
    relevant = set(expected)
    hits = [int(item in relevant) for item in ranked]
    dcg = sum(hit / math.log2(i + 2) for i, hit in enumerate(hits))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    return {"precision_at_5": sum(hits) / len(ranked) if ranked else 0,
            "recall_at_5": sum(hits) / len(relevant) if relevant else 0,
            "mrr": next((1 / (i + 1) for i, hit in enumerate(hits) if hit), 0),
            "hit_rate_at_5": float(any(hits)), "ndcg_at_5": dcg / ideal if ideal else 0}


def regression(current: dict, baseline: dict, sample_size: int, minimum: int = 100, threshold: float = .05) -> list[str]:
    if sample_size < minimum:
        return []
    return [metric for metric in ("recall_at_5", "citation_validity", "abstention_correctness")
            if metric in baseline and current.get(metric, 0) < baseline[metric] - threshold]


def run_evaluation(db: Session, split: str = "held_out") -> EvaluationRun:
    dataset = db.scalar(select(EvaluationDataset).where(EvaluationDataset.version == "synthetic-v1"))
    user = db.get(User, "user-employee")
    if not dataset or not user:
        raise ValueError("Seed the synthetic dataset before running evaluation")
    records = [r for r in dataset.records if r["split"] == split]
    if not records:
        raise ValueError("No records in requested split")
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = "unavailable"
    versions = list(db.scalars(select(PolicyVersion).where(PolicyVersion.indexed.is_(True))))
    run = EvaluationRun(provenance={"dataset_version": dataset.version, "split": split,
        "model": settings.llm_model, "provider": settings.llm_provider, "embedding_model": settings.embedding_model,
        "prompt_version": "quotes-v1", "git_commit": commit, "python": platform.python_version(),
        "platform": platform.platform(), "retrieval": {"candidates": settings.candidate_count, "context": settings.context_count},
        "index_versions": {v.id: v.checksum for v in versions}, "limitations":
        "Template-based repeated questions; held-out records are not independent linguistic generalization tests. "
        "Citation validity verifies identifiers, not factual correctness. No human benchmark review yet."}, metrics={})
    db.add(run)
    db.flush()
    retrieval = []
    abstentions = []
    validity: list[int] = []
    latencies = []
    for record in records:
        started = perf_counter()
        result = answer(db, user, record["question"])
        latencies.append((perf_counter() - started) * 1000)
        scores = retrieval_metrics(record["expected_sources"], [c["document_id"] for c in result["citations"]])
        if record["expected_sources"]:
            retrieval.append(scores)
        abstentions.append(int((not result["supported"]) == record["should_abstain"]))
        if result["citations"]:
            from backend.app.models import PolicyChunk
            validity.extend(int(db.get(PolicyChunk, c["chunk_id"]) is not None) for c in result["citations"])
        db.add(EvaluationResult(run_id=run.id, question_id=record["id"], scores=scores))
    metrics = {key: statistics.mean(s[key] for s in retrieval) for key in retrieval[0]} if retrieval else {}
    metrics.update({"sample_count": len(records), "abstention_correctness": statistics.mean(abstentions),
                    "citation_validity": statistics.mean(validity) if validity else 0,
                    "mean_latency_ms": statistics.mean(latencies),
                    "p95_latency_ms": sorted(latencies)[math.ceil(.95 * len(latencies)) - 1]})
    baseline = db.scalar(select(EvaluationRun).where(EvaluationRun.approved_baseline.is_(True))
                         .order_by(EvaluationRun.created_at.desc()))
    run.metrics = metrics
    run.provenance = {**run.provenance, "regressions": regression(metrics, baseline.metrics, len(records)) if baseline else [],
                      "baseline_id": baseline.id if baseline else None}
    db.commit()
    return run


if __name__ == "__main__":
    import json

    from backend.app.db import SessionLocal
    with SessionLocal() as db:
        result = run_evaluation(db)
        print(json.dumps({"run_id": result.id, "metrics": result.metrics, "provenance": result.provenance}, indent=2))
