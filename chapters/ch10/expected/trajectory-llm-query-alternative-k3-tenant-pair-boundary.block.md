| | |
|---|---|
| run | llm, k = 3, query surface, shape `alternative` |
| boundary | two sellers per question: the anchor product's and the oracle seller with the most products in the oracle |
| questions | 872 |
| answerable: an oracle product inside the boundary | 872 of 872 (1.000) |
| oracle share inside the boundary, p25 / p50 / p75 | 0.143 / 0.214 / 0.333 |
| success | 0.912 ± 0.019 (widest for this n: ± 0.033) |
| tool statuses | filtered 65, malformed 1, ok 1699, over_constrained 30 |
| `filtered` statuses | 65 over 60 questions |
| after a `filtered`, the next step | final 27, query filtered 5, query ok 33 |
| questions with a `filtered` that went on to an ok search | 33 of 60 |
| recovered: met a `filtered`, answer in the oracle | 42 of 60 |
| no `filtered`, answer in the oracle | 753 of 812 |

n = 872. The boundary is the `tenant` each question ran under; the sellers of the oracle's products come from the build, so the answerable count is the ceiling of success under this boundary and needs no planner. The success interval is 1.96 * sqrt(p(1-p)/n).

