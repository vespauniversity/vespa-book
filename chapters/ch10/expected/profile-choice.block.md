| profile named | `llm-tools-alternative-k3` | `llm-query-alternative-k3` | `llm-tools-alternative-k20` | `llm-query-alternative-k20` | `llm-query-alternative-k3-allprofiles` |
|---|---|---|---|---|---|
| `hybrid_rrf` | 0 | 936 | 0 | 958 | 71 |
| `bm25_tuned` | 18 | 600 | 121 | 645 | 0 |
| `bm25_weighted` | 0 | 0 | 0 | 0 | 310 |
| `bm25_title` | 0 | 0 | 0 | 0 | 280 |
| `semantic` | 55 | 5 | 60 | 4 | 14 |
| `bm25_all` | 0 | 0 | 0 | 0 | 99 |
| no profile named | 1,605 | 50 | 1,473 | 40 | 992 |
| statements | 1,678 | 1,591 | 1,654 | 1,647 | 1,766 |
| questions | 872 | 872 | 872 | 872 | 872 |

Each column is one log: how many statements named each rank profile in their `ranking` argument - every `search` call on the tool surface, every `query` statement on the query surface, refused ones included. A statement that named none ran under `hybrid_rrf`, the default on both surfaces. Counts from one model run per log; no interval.

