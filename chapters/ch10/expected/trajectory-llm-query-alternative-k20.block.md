| | |
|---|---|
| run | llm, k = 20, shape `alternative` |
| questions | 872 |
| success | 0.911 ± 0.019 (widest for this n: ± 0.033) |
| hit@k | 0.983 |
| precision@k | 0.807 |
| context bytes, mean | 4,010 |
| tool statuses | malformed 2, ok 1589, over_constrained 87 |
| queries per task, p50 / p95 | 2 / 4 |
| surface | query |
| invalid queries per task | 0.002 |

n = 872. The interval is 1.96 * sqrt(p(1-p)/n); the widest case for this n is shown because the observed-rate interval collapses at 0 and 1.

