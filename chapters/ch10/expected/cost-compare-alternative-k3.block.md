| | prompt characters per task | tokens per task | cost per task, $ | tokens per task, the API's count | cost per task by that count, $ | model turns per task | model time per task, s | queries per task, p50 / p95 |
|---|---|---|---|---|---|---|---|---|
| tool surface | 8,763 | 2,343 | 0.005 | 2,343 | 0.005 | 2.99 | 6.5 | 2 / 3 |
| query surface, the chapter's description | 20,196 | 5,143 | 0.010 | — | — | 2.86 | 5.7 | 2 / 3 |
| query surface, the engine's description | 34,989 | 9,342 | 0.019 | — | — | 2.99 | 6.1 | 2 / 4 |
| query surface, the engine's description without its explanation lines | 23,729 | 6,939 | 0.014 | 6,939 | 0.014 | 3.00 | 5.1 | 2 / 4 |
| the chapter's description minus the tool surface | +11,434 [+11,087, +11,790], real | +2,800 [+2,711, +2,889], real | +0.006 [+0.005, +0.006], real | — | — | -0.13 [-0.17, -0.08], real | -0.8 [-1.0, -0.7], real | -0.10 [-0.14, -0.05], real (mean) |
| the engine's description minus the chapter's | +14,793 [+14,264, +15,365], real | +4,200 [+4,058, +4,352], real | +0.008 [+0.008, +0.009], real | — | — | +0.12 [+0.08, +0.17], real | +0.5 [+0.3, +0.6], real | +0.16 [+0.11, +0.21], real (mean) |
| the engine's description without its explanation lines minus with them | -11,260 [-11,863, -10,688], real | -2,403 [-2,565, -2,247], real | -0.005 [-0.005, -0.004], real | — | — | +0.02 [-0.03, +0.07], inside the noise | -1.0 [-1.2, -0.9], real | +0.12 [+0.07, +0.18], real (mean) |

n = 872. One pass of the model per row, a record. Differences question by question, with a bootstrap interval. Prompt characters are summed over a task's model turns as the log records them (a turn asked again after an empty reply counted once); tokens are each prompt's count under the o200k_base encoding plus the request's 46-token wrapping, summed the same way, and cost is tokens x $2 per million input tokens, replies not priced. Model time is the provider's, as the loop timed it. Queries per task: p50 / p95 as each run's summary block (`eval_trajectory.py --block summary`) gives them; their differences are taken here, question by question. Where a log carries the provider's own count of each request (`usage`, recorded by the loop from 2026-11-22 on), its prompt tokens per task and their cost at the same price stand beside the count — the two agree on every request of every such row; a log without it shows a dash.

