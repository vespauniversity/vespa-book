| | |
|---|---|
| run | llm, k = 3, shape `alternative` |
| questions | 872 |
| success | 0.901 ± 0.020 (widest for this n: ± 0.033) |
| hit@k | 0.927 |
| precision@k | 0.805 |
| context bytes, mean | 809 |
| tool statuses | malformed 39, ok 1549, over_constrained 159 |
| queries per task, p50 / p95 | 2 / 4 |
| surface | query |
| invalid queries per task | 0.045 |

n = 872. The interval is 1.96 * sqrt(p(1-p)/n); the widest case for this n is shown because the observed-rate interval collapses at 0 and 1.

