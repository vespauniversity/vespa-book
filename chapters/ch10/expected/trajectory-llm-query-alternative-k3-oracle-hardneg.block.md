| | |
|---|---|
| run | llm, k = 3, evidence supplied, shape `alternative` |
| questions | 470 |
| success | 0.843 ± 0.033 (widest for this n: ± 0.045) |
| hit@k | 0.921 |
| precision@k | 0.764 |
| context bytes, mean | 861 |
| tool statuses | malformed 1, ok 866, over_constrained 35 |
| queries per task, p50 / p95 | 2 / 4 |
| surface | query |
| invalid queries per task | 0.002 |

n = 470. The interval is 1.96 * sqrt(p(1-p)/n); the widest case for this n is shown because the observed-rate interval collapses at 0 and 1. Hard-negative subset: the 470 questions, of 872, whose pool holds at least one product labelled irrelevant (I).

