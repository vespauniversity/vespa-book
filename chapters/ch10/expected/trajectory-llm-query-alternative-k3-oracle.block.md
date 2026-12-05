| | |
|---|---|
| run | llm, k = 3, evidence supplied, shape `alternative` |
| questions | 872 |
| success | 0.905 ± 0.019 (widest for this n: ± 0.033) |
| hit@k | 0.953 |
| precision@k | 0.848 |
| context bytes, mean | 848 |
| tool statuses | malformed 1, ok 1538, over_constrained 54 |
| queries per task, p50 / p95 | 2 / 4 |
| surface | query |
| invalid queries per task | 0.001 |

n = 872. The interval is 1.96 * sqrt(p(1-p)/n); the widest case for this n is shown because the observed-rate interval collapses at 0 and 1.

