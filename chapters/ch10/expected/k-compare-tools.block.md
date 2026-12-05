| | success | queries per task, p50 / p95 | context bytes, mean | invalid queries per task |
|---|---|---|---|---|
| k = 3 | 0.911 ± 0.019 | 2 / 3 | 945 | 0.001 |
| k = 20 | 0.905 ± 0.019 | 2 / 3 | 4,614 | 0.002 |
| difference | -0.006 [-0.018, +0.007], inside the noise | +0.00 [-0.04, +0.05], inside the noise (mean) | +3669 [+3516, +3830], real (mean) | +0.001 [-0.002, +0.006], inside the noise (mean) |

| | hit@k | precision@k |
|---|---|---|
| k = 3 | 0.960 | 0.819 |
| k = 20 | 0.998 | 0.799 |

n = 872. Difference = k = 20 minus k = 3, question by question, with a bootstrap interval; success is 1 or 0 per question, queries and bytes are per question. Invalid queries per task = statements or calls refused, over questions.

