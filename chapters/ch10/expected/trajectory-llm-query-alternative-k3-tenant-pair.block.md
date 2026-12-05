| | |
|---|---|
| run | llm, k = 3, shape `alternative` |
| questions | 872 |
| success | 0.912 ± 0.019 (widest for this n: ± 0.033) |
| hit@k | 0.966 |
| precision@k | 0.858 |
| context bytes, mean | 747 |
| tool statuses | filtered 65, malformed 1, ok 1699, over_constrained 30 |
| queries per task, p50 / p95 | 2 / 4 |
| surface | query |
| invalid queries per task | 0.001 |

n = 872. The interval is 1.96 * sqrt(p(1-p)/n); the widest case for this n is shown because the observed-rate interval collapses at 0 and 1.

