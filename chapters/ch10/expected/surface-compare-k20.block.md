| | success | queries per task, p50 / p95 | context bytes, mean | invalid queries per task |
|---|---|---|---|---|
| tool surface | 0.905 ± 0.019 | 2 / 3 | 4,614 | 0.002 |
| query surface | 0.911 ± 0.019 | 2 / 4 | 4,010 | 0.002 |
| difference | +0.006 [-0.003, +0.016], inside the noise | +0.02 [-0.02, +0.07], inside the noise (mean) | -604 [-722, -488], real (mean) | +0.000 [-0.005, +0.005], inside the noise (mean) |

n = 872. Difference = query surface minus tool surface, question by question, with a bootstrap interval; success is 1 or 0 per question, queries and bytes are per question. Invalid queries per task = statements or calls refused, over questions.

