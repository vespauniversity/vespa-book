| | success | queries per task, p50 / p95 | context bytes, mean | invalid queries per task |
|---|---|---|---|---|
| k = 3 | 0.912 ± 0.019 | 2 / 3 | 862 | 0.001 |
| k = 20 | 0.911 ± 0.019 | 2 / 4 | 4,010 | 0.002 |
| difference | -0.001 [-0.015, +0.013], inside the noise | +0.12 [+0.07, +0.17], real (mean) | +3148 [+3011, +3296], real (mean) | +0.001 [-0.002, +0.006], inside the noise (mean) |

| | hit@k | precision@k |
|---|---|---|
| k = 3 | 0.945 | 0.795 |
| k = 20 | 0.983 | 0.807 |

n = 872. Difference = k = 20 minus k = 3, question by question, with a bootstrap interval; success is 1 or 0 per question, queries and bytes are per question. Invalid queries per task = statements or calls refused, over questions.

