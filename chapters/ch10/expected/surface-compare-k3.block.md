| | success | queries per task, p50 / p95 | context bytes, mean | invalid queries per task |
|---|---|---|---|---|
| tool surface | 0.911 ± 0.019 | 2 / 3 | 945 | 0.001 |
| query surface | 0.912 ± 0.019 | 2 / 3 | 862 | 0.001 |
| difference | +0.001 [-0.011, +0.014], inside the noise | -0.10 [-0.14, -0.05], real (mean) | -83 [-105, -60], real (mean) | +0.000 [-0.003, +0.003], inside the noise (mean) |

n = 872. Difference = query surface minus tool surface, question by question, with a bootstrap interval; success is 1 or 0 per question, queries and bytes are per question. Invalid queries per task = statements or calls refused, over questions.

