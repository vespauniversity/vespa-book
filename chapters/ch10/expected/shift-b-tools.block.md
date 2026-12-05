| profile | agent statements, ndcg@10: mean (p25 / p50 / p75) | human query in the pool | human query over the corpus | agent − human, in the pool | agent − human, over the corpus |
|---|---|---|---|---|---|
| bm25_tuned | 0.760 (0.653 / 0.796 / 0.917), n = 1,677 | 0.699 (0.593 / 0.742 / 0.855) | 0.444 (0.174 / 0.461 / 0.695) | +0.058 [+0.045, +0.069], real | +0.322 [+0.306, +0.339], real |
| semantic | 0.776 (0.668 / 0.811 / 0.921), n = 1,677 | 0.735 (0.622 / 0.775 / 0.875) | 0.459 (0.227 / 0.472 / 0.702) | +0.043 [+0.033, +0.054], real | +0.335 [+0.317, +0.351], real |
| hybrid_rrf | 0.780 (0.678 / 0.809 / 0.927), n = 1,677 | 0.730 (0.622 / 0.778 / 0.870) | 0.474 (0.237 / 0.495 / 0.713) | +0.049 [+0.038, +0.060], real | +0.315 [+0.298, +0.331], real |
| phased | 0.782 (0.682 / 0.815 / 0.923), n = 1,677 | 0.735 (0.637 / 0.782 / 0.871) | 0.501 (0.270 / 0.544 / 0.745) | +0.049 [+0.037, +0.059], real | +0.291 [+0.273, +0.307], real |

| profile | agent statements, recall@100: mean (p25 / p50 / p75) | human query in the pool | human query over the corpus | agent − human, in the pool | agent − human, over the corpus |
|---|---|---|---|---|---|
| bm25_tuned | 0.922 (0.938 / 1.000 / 1.000), n = 1,677 | 0.918 (0.933 / 1.000 / 1.000) | 0.638 (0.438 / 0.688 / 0.900) | +0.007 [-0.004, +0.018], inside the noise | +0.308 [+0.292, +0.323], real |
| semantic | 1.000 (1.000 / 1.000 / 1.000), n = 1,677 | 1.000 (1.000 / 1.000 / 1.000) | 0.691 (0.522 / 0.758 / 0.933) | +0.000 [+0.000, +0.000], inside the noise | +0.334 [+0.320, +0.347], real |
| hybrid_rrf | 1.000 (1.000 / 1.000 / 1.000), n = 1,677 | 1.000 (1.000 / 1.000 / 1.000) | 0.679 (0.500 / 0.750 / 0.933) | +0.000 [+0.000, +0.000], inside the noise | +0.344 [+0.329, +0.357], real |
| phased | 1.000 (1.000 / 1.000 / 1.000), n = 1,677 | 1.000 (1.000 / 1.000 / 1.000) | 0.679 (0.500 / 0.750 / 0.933) | +0.000 [+0.000, +0.000], inside the noise | +0.344 [+0.329, +0.357], real |

n = 1677 statements from 872 questions of the tools surface, k = 3; left out: 1 refused by the engine when the agent sent them, 0 with no word to score in a `query` argument, a `query` parameter or an `embed(…)` (words written into the YQL itself, as `title contains …`, are not read), 0 grouping calls. Each statement's words, the agent's own conditions dropped, and its question's human query are sent as the book's request for each profile (100 hits) and scored against that question's human judgements: in the question's pool, the paired comparison (same candidates, same labels, only the wording differs), and the human query also over the whole corpus, as context. Mean, then p25 / p50 / p75; difference = agent minus the human query of the same question, per statement, with a bootstrap interval. Profile order by mean ndcg@10, read off the means with no profile-against-profile interval - agent: phased > hybrid_rrf > semantic > bm25_tuned; human in the pool: semantic > phased > hybrid_rrf > bm25_tuned; human over the corpus: phased > hybrid_rrf > semantic > bm25_tuned.

