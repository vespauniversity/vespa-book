| | success | queries per task, p50 / p95 | context bytes, mean | invalid queries per task |
|---|---|---|---|---|
| no boundary | 0.912 ± 0.019 | 2 / 3 | 862 | 0.001 |
| boundary of 2 sellers (pair) | 0.912 ± 0.019 | 2 / 4 | 747 | 0.001 |
| difference | +0.000 [-0.022, +0.022], inside the noise | +0.30 [+0.22, +0.37], real (mean) | -116 [-149, -84], real (mean) | +0.000 [-0.003, +0.003], inside the noise (mean) |

| | tool statuses |
|---|---|
| no boundary | malformed 1, ok 1583, over_constrained 38 |
| boundary of 2 sellers (pair) | filtered 65, malformed 1, ok 1699, over_constrained 30 |

n = 872. Difference = boundary of 2 sellers (pair) minus no boundary, question by question, with a bootstrap interval; success is 1 or 0 per question, queries and bytes are per question. Invalid queries per task = statements or calls refused, over questions.

