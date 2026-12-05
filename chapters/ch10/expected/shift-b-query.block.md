| profile | agent statements, ndcg@10: mean (p25 / p50 / p75) | human query in the pool | human query over the corpus | agent − human, in the pool | agent − human, over the corpus |
|---|---|---|---|---|---|
| bm25_tuned | 0.772 (0.664 / 0.806 / 0.917), n = 1,340 | 0.699 (0.593 / 0.742 / 0.855) | 0.444 (0.174 / 0.461 / 0.697) | +0.067 [+0.054, +0.080], real | +0.320 [+0.301, +0.338], real |
| semantic | 0.783 (0.685 / 0.813 / 0.921), n = 1,340 | 0.735 (0.622 / 0.775 / 0.875) | 0.459 (0.227 / 0.472 / 0.702) | +0.047 [+0.036, +0.058], real | +0.325 [+0.307, +0.342], real |
| hybrid_rrf | 0.787 (0.692 / 0.816 / 0.927), n = 1,340 | 0.730 (0.622 / 0.779 / 0.870) | 0.473 (0.237 / 0.495 / 0.713) | +0.054 [+0.043, +0.066], real | +0.309 [+0.291, +0.326], real |
| phased | 0.789 (0.693 / 0.817 / 0.928), n = 1,340 | 0.735 (0.637 / 0.782 / 0.871) | 0.501 (0.270 / 0.544 / 0.745) | +0.051 [+0.040, +0.063], real | +0.283 [+0.265, +0.300], real |

| profile | agent statements, recall@100: mean (p25 / p50 / p75) | human query in the pool | human query over the corpus | agent − human, in the pool | agent − human, over the corpus |
|---|---|---|---|---|---|
| bm25_tuned | 0.938 (0.941 / 1.000 / 1.000), n = 1,340 | 0.918 (0.933 / 1.000 / 1.000) | 0.638 (0.438 / 0.688 / 0.900) | +0.023 [+0.012, +0.034], real | +0.312 [+0.296, +0.328], real |
| semantic | 1.000 (1.000 / 1.000 / 1.000), n = 1,340 | 1.000 (1.000 / 1.000 / 1.000) | 0.691 (0.522 / 0.758 / 0.933) | +0.000 [+0.000, +0.000], inside the noise | +0.320 [+0.305, +0.336], real |
| hybrid_rrf | 1.000 (1.000 / 1.000 / 1.000), n = 1,340 | 1.000 (1.000 / 1.000 / 1.000) | 0.679 (0.500 / 0.750 / 0.933) | +0.000 [+0.000, +0.000], inside the noise | +0.336 [+0.320, +0.351], real |
| phased | 1.000 (1.000 / 1.000 / 1.000), n = 1,340 | 1.000 (1.000 / 1.000 / 1.000) | 0.679 (0.500 / 0.750 / 0.933) | +0.000 [+0.000, +0.000], inside the noise | +0.336 [+0.320, +0.351], real |

n = 1340 statements from 871 questions of the query surface, k = 3; left out: 1 refused by the engine when the agent sent them, 250 with no word to score in a `query` argument, a `query` parameter or an `embed(…)` (words written into the YQL itself, as `title contains …`, are not read), 0 grouping calls. Each statement's words, the agent's own conditions dropped, and its question's human query are sent as the book's request for each profile (100 hits) and scored against that question's human judgements: in the question's pool, the paired comparison (same candidates, same labels, only the wording differs), and the human query also over the whole corpus, as context. Mean, then p25 / p50 / p75; difference = agent minus the human query of the same question, per statement, with a bootstrap interval. Profile order by mean ndcg@10, read off the means with no profile-against-profile interval - agent: phased > hybrid_rrf > semantic > bm25_tuned; human in the pool: phased > semantic > hybrid_rrf > bm25_tuned; human over the corpus: phased > hybrid_rrf > semantic > bm25_tuned.

