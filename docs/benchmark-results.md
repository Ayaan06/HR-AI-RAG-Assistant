# Measured results

Recorded during local verification on 2026-12-14. Default offline extractive mode,
256-dimensional lexical hashes, PostgreSQL 17 with pgvector in Docker Desktop,
Windows 11 host, Python 3.12. No external model calls.

| Check | Observed result |
| --- | --- |
| Python unit/API/MCP/evaluation suite | 19 passed in 61.43 seconds |
| Python static analysis | Ruff passed; mypy passed on 18 source files |
| Frontend production build | Passed with TypeScript compilation |
| Browser employee flow | 1 passed in 3.3 seconds |
| PostgreSQL API smoke | Login, retrieval, citations, RBAC and evaluation passed |
| Seeded population | 10,000 employees; 50,000 leave records; 50 policies |
| Index | 150 chunks and 150 embeddings |

First measured held-out-template run (100 records):

| Metric | Result |
| --- | ---: |
| Source precision, up to five returned documents | 0.67556 |
| Recall@5 | 1.0 |
| MRR / hit rate / nDCG | 1.0 |
| Citation identifier existence | 1.0 |
| Abstention agreement | 1.0 |
| Mean response latency | 62.34 ms |
| P95 response latency | 94.17 ms |

Small HTTP load smoke, 20 requests at concurrency four: zero errors, mean 309.63 ms,
p95 341.26 ms, 12.59 requests/second. This is not a capacity benchmark; it does not
sample resource utilization or include live-provider latency. Hardware was not
controlled. Full raw run files are generated under ignored `runtime/` locally.

The dataset repeats topic templates. Perfect recall and identifier metrics do not
establish generalization, factual correctness or safety resistance. Do not compare
these numbers with live-model benchmarks. See [methodology](evaluation-framework.md).
