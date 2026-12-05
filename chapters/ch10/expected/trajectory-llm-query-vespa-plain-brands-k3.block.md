| | |
|---|---|
| run | llm, k = 3, shape `brands` |
| questions | 872 |
| brand recall, mean | 0.529 |
| brand precision, mean | 0.915 |
| context bytes, mean | 1,607 |
| tool statuses | malformed 10, ok 2465, over_constrained 90 |
| queries per task, p50 / p95 | 3 / 4 |
| surface | query |
| invalid queries per task | 0.011 |

n = 872. Recall: the share of the oracle's brands the table names; precision: the share of the table's brands the oracle names.

