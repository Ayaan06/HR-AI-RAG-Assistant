# Evaluation methodology

The generated dataset contains 500 records: 400 development rows and 100 held-out
rows. Rows are repeated topic templates, so the split is **not an independent
generalization benchmark**. Representative human review has not been completed.
The current records cover known policy titles and deliberately absent benefits;
the full safety, jurisdiction, conflict, tool and historical benchmark taxonomy
from the brief is not yet generated.

Each run stores dataset/split, provider/model, prompt identifier, embedding model,
retrieval parameters, index checksums, Git SHA where available, platform and scores.
Container builds without Git metadata record `unavailable` rather than inventing it.

Metrics: source precision among returned unique documents (up to five), Recall@5,
MRR, hit rate, nDCG, abstention agreement, source-identifier existence and latency.
Identifier validity is not factual accuracy. Exact-quote enforcement constrains
claims, but relevance and completeness still need independent evaluation.

System administrators can approve a run with at least 100 samples as a baseline.
Subsequent runs compare recall, citation validity and abstention agreement with a
0.05 absolute regression threshold. This simple sample guard is not a statistical
significance test. Distribution drift and category drift are not implemented.

Unit/API tests separately exercise cross-user access, policy scope, prompt injection
quarantine, invalid tool arguments and session revocation. Live-provider testing,
LLM judges, RAGAS, retrieval ablations and calibrated quality targets remain pending.
