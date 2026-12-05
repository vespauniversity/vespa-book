| | |
|---|---|
| run | llm, k = 20, shape `alternative` |
| questions | 872 |
| success | 0.905 ± 0.019 (widest for this n: ± 0.033) |
| hit@k | 0.998 |
| precision@k | 0.799 |
| context bytes, mean | 4,614 |
| tool statuses | malformed 2, ok 1729, over_constrained 7 |
| queries per task, p50 / p95 | 2 / 3 |
| surface | tools |
| invalid queries per task | 0.002 |

n = 872. The interval is 1.96 * sqrt(p(1-p)/n); the widest case for this n is shown because the observed-rate interval collapses at 0 and 1.

