# Chapter 10 — Agentic Search: Retrieval for a Non-Human Consumer

This directory is the code for Chapter 10 of *Production AI Search with Vespa*. It puts a different caller in front of the search service the earlier chapters built: an **agent**, a language model that is given a task and decides each next action itself, based on what it has seen so far. The catalogue, the rank profiles, the filters and the seller boundary are all the earlier chapters'. The consumer is different.

The chapter's tasks are like the one it opens with:

> Find an acceptable alternative to "#10 Security Tinted Self-Seal Envelopes - No Window - EnveGuard, Size 4-1/8 X 9-1/2 Inches - White - 24 LB - 100 Count (34100)" that is not made by the same brand.

Nobody tells the agent the brand. The title says EnveGuard, but the catalogue records the maker as Aimoh. The agent has to search for the product, read who makes it, search again with that brand excluded, and pick one product from what comes back.

The central question is diagnostic: when an agent answers wrongly, was the right evidence never retrieved, or did the agent have it and use it badly? The chapter answers it with an **oracle comparison**: run the same tasks once with the agent finding its own evidence and once with the right evidence handed to it, and see how much of the failure disappears. Around that measurement, it works through the other defaults that change when the caller is a model: how to expose the engine to an agent, how many results to hand it, what a search should say when there are no results, how permissions hold when the agent writes the query, whether an evaluation set built from people's queries still applies, and what an agent's workload costs the engine.

The book explains what each step does and why. This page is the practical half: what to run, in the same order as the chapter, what you should see, and what to do when something goes wrong.

## What is in this directory

```
chapters/ch10/
├── app/                                  the application package Vespa deploys
│   ├── services.xml                      Chapter 9's, plus <skills><schemas/></skills>:
│   │                                     the engine publishes a description of its schema for agents
│   ├── schemas/
│   │   ├── product.sd                    Chapter 8's fields, plus explanation: lines for agents
│   │   ├── user.sd                       Chapter 9's user document type, not used here
│   │   └── product/                      one file per rank profile; only these three carry
│   │       ├── hybrid_rrf.profile        explanation lines, because they are the three
│   │       ├── bm25_tuned.profile        the agent is offered
│   │       ├── semantic.profile
│   │       └── …                         Chapters 3 to 9's profiles, unchanged
│   └── search/query-profiles/            Chapter 8's default and tenant query profiles, unchanged
├── chapter.toml                          what bootstrap.sh needs for this chapter, including the Vespa image
├── build_multihop_set.py                 turns the test queries into 872 two-step questions
├── agent_loop.py                         the agent loop, with the rules planner and the model planner
├── tools_schema.py                       the tools the agent calls: search, lookup, group and query
├── schema_skill.py                       generates the chapter's description of the catalogue for the model
├── trajectory_lean.py                    writes the lean copy of a model log, prompts replaced by their size
├── eval_trajectory.py                    scores a log: success, hit@k, precision@k, context bytes, statuses
├── oracle_compare.py                     retrieved against supplied evidence, question by question
├── surface_compare.py                    two logs compared question by question: surfaces, k, the boundary
├── cost_compare.py                       prompt tokens, cost and model time per task
├── analyze_query_distribution.py         the agent's queries against the shoppers' (shift A and B),
│                                         and which rank profile each statement named
├── fanout_latency.py                     replays the rules planner's requests with several loops at once
├── COMMANDS.md                           every command, as run for the book, with wall times
└── expected/                             the book's reference output
    └── trajectories/                     the logs every scoring command reads, lean copies for the model
```

The evaluation, query and feed tools are shared by every chapter and live in `shared/tools/`.

## What you need

The same as Chapter 9, with a newer Vespa image and, only if you want to run the model yourself, an API key.

|  | Version used for the book | Notes |
| :---- | :---- | :---- |
| Docker | — | Give it **4 CPUs and 10 GB of memory**. Docker Desktop or Rancher Desktop both work. |
| Python | 3.11 (3.11.13) | Only needed to create the virtual environment. |
| Vespa CLI | 8.562.17 | macOS: `brew install vespa-cli`. Linux and Windows: the Vespa GitHub releases page. |
| Vespa image | `vespaengine/vespa:8.788.13` | **Newer than Chapters 2 to 9.** It is the first release that serves the engine's own description of a schema. `bootstrap.sh` uses it by default for this chapter. |
| Models | `bge-small-en-v1.5`, `colbertv2.0`, the Chapter 7 cross-encoder | Already pinned. The rank profiles the agent can name were built on them. |
| Model API key | `OPENAI_API_KEY` | **Optional.** Only `agent_loop.py --planner llm` uses it. Every number in the chapter can be reproduced or read without one. |
| Network | — | Access to Hugging Face when starting from an empty machine; access to the model's API only for model runs. |

Every pinned version is listed in `docs/pins.md` at the repository root.

## Run it

From the repository root:

```
./bootstrap.sh ch10 --fresh
```

The earlier chapters' image refuses this chapter's package, so the chapter starts a new container and feeds the catalogue again. If no container is running, `./bootstrap.sh ch10` does the same thing. If a container from Chapter 9 is running, the script stops before changing anything and names the flag:

```
   vespa-book runs vespaengine/vespa:8.751.13, not vespaengine/vespa:8.788.13. Run with --fresh to replace it.
```

The script builds the environment, deploys the package, feeds all 101,341 products with all three embedding components, and fills `tenant_id` with Chapter 8's derivation as one partial update per product. It feeds no `user` document; nothing in this chapter reads one.

On the reference machine (Apple M4 Pro, container VM with 4 CPUs and 10 GB), the feed took 1,936.4 s, the `tenant_id` update 233.3 s, and the whole entrance 38 minutes 30 seconds. On a machine with no corpus build on disk, add about ten minutes to stream and build the dataset first. Your timings will differ.

The deployment prints the same warning as Chapter 8, about `document-summary 'context'`. That is expected; this chapter never uses that summary.

A successful run ends with:

```
== at the start of ch10
   build      builds/esci-us-hard-book-s42-kdd-v4
   image      vespaengine/vespa:8.788.13
   documents  101341
   embedders  embedder=BAAI/bge-small-en-v1.5@5c38ec7c colbert=colbert-ir/colbertv2.0@c1e84128
```

The bootstrap does not build the question file. The first command below does, with no container needed.

## The commands in this chapter

The steps below follow the chapter, section by section. Run them from the repository root after `bootstrap.sh` has finished.

Most commands save their result in `expected/`, replacing the book's copy of that file, so that `git diff chapters/ch10/expected/` shows how your run compares with the book's. To put the book's files back, run `git checkout chapters/ch10/expected/`.

**How long the chapter takes.** On the reference machine:

- **Without the model (no API key): about 2 to 2¾ hours.** The bootstrap takes 38½ minutes (about 10 more on a machine with no dataset downloaded). The question set, every rules-planner run, the scoring, the comparisons and the schema description take about 10 minutes together. The fan-out test takes 8 minutes. The two shift B runs take about an hour if run together, or about 1¾ hours one after the other. Every model number can still be read from the logs that ship in `expected/trajectories/`.
- **With every model run: about a day, and about $145 in API usage.** The chapter has 14 full model runs over the 872 questions. Run one after another, they take about 23 hours; the book ran some three at a time. Rerunning only the two central ones, the model on the tool surface finding its own evidence and the same model handed the answer set, takes about 2 hours and costs about $7.

**Three kinds of number.** Each table below says which kind it is, as the chapter's tables do:

- **Quality** numbers come from the rules planner and the question set. Your run on this build reproduces them.
- **Records** come from one run of the language model. The model accepts only its default sampling temperature, so a rerun of the same command gives a different log and somewhat different numbers. You read these; you do not reproduce them.
- **Cost** numbers, such as latency, were measured once on the reference machine. Yours will differ.

**The model runs are optional.** Every command without `--planner llm` runs without a model and sends nothing outside your machine. The model's logs ship under `expected/trajectories/`, and every scoring command reads them, so you can reach every number in the chapter without a key. If you do run the model, it reads `OPENAI_API_KEY` from the environment or, failing that, from a `.env` file at the repository root (one line, `OPENAI_API_KEY=<your key>`; git ignores the file). It sends the key only to the model's API and never prints it or writes it to a log.

**Budget your time and money before a model run.** Each model command sends all 872 questions to the model, one request per model turn. In the book's runs, each took between about half an hour and two and a half hours, and cost between about $3 and $23 in API usage, at $2 per million input tokens on the run date. `COMMANDS.md` gives the wall time and cost beside each one. The rules-planner commands take under a minute each.

**Two copies of a model log.** A model command writes a full log, with every prompt, under `builds/esci-us-hard-book-s42-kdd-v4/trajectories/`. That log is large, mostly because the same tool list or catalogue description appears in every prompt. `trajectory_lean.py` writes a **lean** copy into `expected/trajectories/`, with each prompt replaced by its length, a checksum and a token count, replacing the book's copy of the same name. The scoring commands read the lean copy. For a log you did not make, the lean command says there is no full log and leaves the book's copy as it is.

**Background runs.** Some long commands below run in the background with `nohup` and write their progress to `chapters/ch10/review/logs/`. Create that folder once with `mkdir -p chapters/ch10/review/logs`, and wait for a background run to finish before running the commands that read its output.

### Retrieval inside a reasoning loop

**The question set.** `build_multihop_set.py` turns each test query into one two-step question: the **anchor** is the query's best Exact match, named by its title only; the **oracle** is the query's Substitute and Exact products whose brand is not the anchor's; the **hard negatives** are its Irrelevant products. A question is kept only when its oracle has at least three products. Every search for a question stays inside its **pool**, every product people judged for that query.

```
.venv/bin/python chapters/ch10/build_multihop_set.py --split test --threshold 3 --out chapters/ch10/expected/multihop-set.json > chapters/ch10/expected/multihop-set.block.md
```

It needs no container. Besides the report, it writes the question file every later command reads, `builds/esci-us-hard-book-s42-kdd-v4/multihop_test.jsonl`.

**What you should see** (quality, deterministic):

| Test split | Count |
| :---- | :---- |
| Queries with judgments | 1,050 |
| Anchors dropped, no brand on file | 42 |
| Questions built | 1,008 |
| Kept at oracle ≥ 3, `alternative` shape | 872 |
| Kept at oracle ≥ 3, `brands` shape | 870 |
| Oracle size per question (median, mean) | 13, 14.1 |
| Hard negatives per question (median, mean) | 1, 3.1 |

**The loop.** `agent_loop.py` asks the **planner** for an action (a search, a lookup by product ID, a grouping or a final answer), runs it, appends what came back to the **evidence**, and repeats until the planner answers or has had four turns. Every search returns **k** results; the loop fixes k, so a planner that asks for more still receives k.

- The **rules planner** follows a fixed two-hop recipe: search for the anchor's title and read the top result's brand, then search for the anchor's category words with that brand excluded and answer with the top result. It needs no model, and its runs are reproducible.
- The **model planner** is a hosted language model, `gpt-6-sol` in the book's runs, shown the tools, the evidence so far and the question on each turn. It replies with one JSON action.

### Where the failure sits: retrieved evidence against supplied evidence

**Retrieving its own evidence.** The rules planner, then the model on the tool surface and on the query surface (both explained in the next section), each finding their own evidence:

```
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner rules --limit 872 --shape alternative --k 3 --out chapters/ch10/expected/trajectories/rules-alternative-k3.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface tools --shape alternative --k 3 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-tools-alternative-k3.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill.md --shape alternative --k 3 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-alternative-k3.jsonl
```

The first needs no key. If you want its timings for *Tail latency and throughput under fan-out*, run it twice and keep the second log, so the timings come from a warm container.

**Handing over only the first hop's facts.** `--oracle` puts the anchor's brand and category words at the head of the evidence before the first turn. The rules planner also runs at k = 20 here, because the next comparisons use those logs:

```
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner rules --limit 872 --shape alternative --k 3 --oracle --out chapters/ch10/expected/trajectories/rules-alternative-k3-oracle.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner rules --limit 872 --shape alternative --k 20 --out chapters/ch10/expected/trajectories/rules-alternative-k20.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner rules --limit 872 --shape alternative --k 20 --oracle --out chapters/ch10/expected/trajectories/rules-alternative-k20-oracle.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface tools --shape alternative --k 3 --oracle --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-tools-alternative-k3-oracle.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill.md --shape alternative --k 3 --oracle --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-alternative-k3-oracle.jsonl
```

**Lean copies and scoring.** If you ran any model command, make its lean copy. Then score every log. Scoring reads the logs and the question file only and sends nothing to the container, so from the book's logs it prints the book's blocks:

```
for f in llm-tools-alternative-k3 llm-tools-alternative-k3-oracle llm-query-alternative-k3 llm-query-alternative-k3-oracle llm-tools-alternative-k20 llm-query-alternative-k20 llm-tools-brands-k3 llm-query-brands-k3; do .venv/bin/python chapters/ch10/trajectory_lean.py builds/esci-us-hard-book-s42-kdd-v4/trajectories/$f.jsonl --out chapters/ch10/expected/trajectories/$f.jsonl; done
for f in rules-alternative-k3 rules-alternative-k3-oracle rules-alternative-k20 rules-alternative-k20-oracle rules-brands-k3 llm-tools-alternative-k3 llm-tools-alternative-k3-oracle llm-query-alternative-k3 llm-query-alternative-k3-oracle llm-tools-alternative-k20 llm-query-alternative-k20 llm-tools-brands-k3 llm-query-brands-k3; do .venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/$f.jsonl --split test --out chapters/ch10/expected/trajectory-$f.json --block summary > chapters/ch10/expected/trajectory-$f.block.md; done
```

The loop covers logs that later sections make (k = 20 and `brands`); from the book's copies they are already there.

**What you should see** (`trajectory-rules-alternative-k3` is quality; `trajectory-llm-tools-alternative-k3` is a record):

|  | Rules planner | Model, tool surface |
| :---- | :---- | :---- |
| Success | 0.869 ± 0.022 | 0.911 ± 0.019 |
| hit@k | 0.969 | 0.960 |
| precision@k | 0.868 | 0.819 |
| Context bytes per task, mean | 635 | 945 |
| Queries per task, p50 / p95 | 2 / 2 | 2 / 3 |

**Success** is the share of questions whose answer is in the oracle, with a binomial interval, 1.96 × √(p(1−p)/n).

**Handing over the answer set.** `--oracle-products` puts every product of the question's oracle, with its ID, title and brand, into the evidence before the first turn. The rules commands need no key; the model command runs in the background:

```
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner rules --limit 872 --shape alternative --k 3 --oracle-products --out chapters/ch10/expected/trajectories/rules-alternative-k3-oracle-products.jsonl
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/rules-alternative-k3-oracle-products.jsonl --split test --out chapters/ch10/expected/trajectory-rules-alternative-k3-oracle-products.json --block summary > chapters/ch10/expected/trajectory-rules-alternative-k3-oracle-products.block.md
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/rules-alternative-k3.jsonl chapters/ch10/expected/trajectories/rules-alternative-k3-oracle-products.jsonl --split test --out chapters/ch10/expected/oracle-compare-rules-tools-k3-products.json --block compare-products > chapters/ch10/expected/oracle-compare-rules-tools-k3-products.block.md
mkdir -p chapters/ch10/review/logs
nohup .venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface tools --shape alternative --k 3 --oracle-products --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-tools-alternative-k3-oracle-products.jsonl > chapters/ch10/review/logs/oracle-products-tools.stderr 2>&1 &
```

Once the background run has finished (or straight away, to read the book's log):

```
.venv/bin/python chapters/ch10/trajectory_lean.py builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-tools-alternative-k3-oracle-products.jsonl --out chapters/ch10/expected/trajectories/llm-tools-alternative-k3-oracle-products.jsonl
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/llm-tools-alternative-k3-oracle-products.jsonl --split test --out chapters/ch10/expected/trajectory-llm-tools-alternative-k3-oracle-products.json --block summary > chapters/ch10/expected/trajectory-llm-tools-alternative-k3-oracle-products.block.md
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-tools-alternative-k3-oracle-products.jsonl --split test --out chapters/ch10/expected/oracle-compare-llm-tools-k3-products.json --block compare-products > chapters/ch10/expected/oracle-compare-llm-tools-k3-products.block.md
```

**Comparing retrieved against the first hop's facts.** Question by question, with a bootstrap interval:

```
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/rules-alternative-k3.jsonl chapters/ch10/expected/trajectories/rules-alternative-k3-oracle.jsonl --split test --out chapters/ch10/expected/oracle-compare-rules-tools-k3.json --block compare > chapters/ch10/expected/oracle-compare-rules-tools-k3.block.md
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/rules-alternative-k20.jsonl chapters/ch10/expected/trajectories/rules-alternative-k20-oracle.jsonl --split test --out chapters/ch10/expected/oracle-compare-rules-tools-k20.json --block compare > chapters/ch10/expected/oracle-compare-rules-tools-k20.block.md
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-tools-alternative-k3-oracle.jsonl --split test --out chapters/ch10/expected/oracle-compare-llm-tools-k3.json --block compare > chapters/ch10/expected/oracle-compare-llm-tools-k3.block.md
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k3-oracle.jsonl --split test --out chapters/ch10/expected/oracle-compare-llm-query-k3.json --block compare > chapters/ch10/expected/oracle-compare-llm-query-k3.block.md
```

**What you should see**, k = 3, success:

| Evidence | Model, tool surface (record) | Model, query surface (record) | Rules planner (quality) |
| :---- | :---- | :---- | :---- |
| Retrieved by the planner | 0.911 ± 0.019 | 0.912 ± 0.019 | 0.869 ± 0.022 |
| First hop's facts supplied | 0.906 ± 0.019 | 0.905 ± 0.019 | 0.870 ± 0.022 |
| Difference | −0.005 [−0.016, +0.008] | −0.007 [−0.019, +0.005] | +0.001 [+0.000, +0.003] |
| Answer set supplied | 0.991 ± 0.006 | not run | 1.000 ± 0.000 |
| Difference from retrieved | +0.080 [+0.063, +0.100] | | +0.131 [+0.110, +0.154] |

The first hop's facts change nothing these questions can see. The answer set closes most of the gap, so the failure is retrieval's and sits after the first hop: in the second search and in what the planner takes from it.

**Where the hard negatives are.** The same logs, scored over the 470 questions whose pool holds at least one Irrelevant product. Nothing runs again:

```
for f in rules-alternative-k3 rules-alternative-k3-oracle llm-tools-alternative-k3 llm-tools-alternative-k3-oracle llm-query-alternative-k3 llm-query-alternative-k3-oracle; do .venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/$f.jsonl --split test --subset hardneg --out chapters/ch10/expected/trajectory-$f-hardneg.json --block summary-hardneg > chapters/ch10/expected/trajectory-$f-hardneg.block.md; done
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/rules-alternative-k3.jsonl chapters/ch10/expected/trajectories/rules-alternative-k3-oracle.jsonl --split test --subset hardneg --out chapters/ch10/expected/oracle-compare-rules-tools-k3-hardneg.json --block compare-hardneg > chapters/ch10/expected/oracle-compare-rules-tools-k3-hardneg.block.md
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-tools-alternative-k3-oracle.jsonl --split test --subset hardneg --out chapters/ch10/expected/oracle-compare-llm-tools-k3-hardneg.json --block compare-hardneg > chapters/ch10/expected/oracle-compare-llm-tools-k3-hardneg.block.md
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k3-oracle.jsonl --split test --subset hardneg --out chapters/ch10/expected/oracle-compare-llm-query-k3-hardneg.json --block compare-hardneg > chapters/ch10/expected/oracle-compare-llm-query-k3-hardneg.block.md
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/llm-tools-alternative-k3-oracle-products.jsonl --split test --subset hardneg --block summary-hardneg --out chapters/ch10/expected/trajectory-llm-tools-alternative-k3-oracle-products-hardneg.json > chapters/ch10/expected/trajectory-llm-tools-alternative-k3-oracle-products-hardneg.block.md
.venv/bin/python chapters/ch10/oracle_compare.py chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-tools-alternative-k3-oracle-products.jsonl --split test --subset hardneg --out chapters/ch10/expected/oracle-compare-llm-tools-k3-products-hardneg.json --block compare-products-hardneg > chapters/ch10/expected/oracle-compare-llm-tools-k3-products-hardneg.block.md
```

**What you should see:** retrieved success falls to 0.851 ± 0.032 for the model on the tool surface, 0.853 ± 0.032 on the query surface and 0.806 ± 0.036 for the rules planner. The answer set raises the model to 0.983 ± 0.012, +0.132 [+0.102, +0.164].

### Designing a query surface an agent can program

**Two surfaces.** On the **tool surface**, the model calls three tools, `search`, `lookup` and `group`, and each tool writes the request. Their definitions are in `tools_schema.py`. On the **query surface**, the model writes YQL statements itself and sends them through a `query` tool, shown a description of the catalogue on every turn.

**The chapter's description.** `schema_skill.py` generates it from the deployed package and lists only the three rank profiles the tool surface offers. The `--note` paragraph is the owner's summary of what Chapters 3 and 5 measured:

```
.venv/bin/python chapters/ch10/schema_skill.py --app chapters/ch10/app --profiles hybrid_rrf,bm25_tuned,semantic --note 'Measured in earlier chapters against the human relevance labels of this catalogue: `hybrid_rrf`, the keyword and vector rankings merged by rank, ranked better than `bm25_tuned` (keyword only) and than `semantic` (the vector side alone), and further down its list reaches more labelled products than `bm25_tuned` and as many as `semantic`; among keyword-only rankings `bm25_tuned` ranked best.' --out chapters/ch10/expected/skill.md
```

It prints the description and writes it to `expected/skill.md`, 3,809 characters. Every query-surface command takes that file with `--skill`, so the text the model saw is that file, byte for byte.

**The two surfaces, compared.** Both pairs of logs were made above or in *Precision over recall*; this reads them question by question:

```
.venv/bin/python chapters/ch10/surface_compare.py chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl --split test --block surfaces --out chapters/ch10/expected/surface-compare-k3.json > chapters/ch10/expected/surface-compare-k3.block.md
.venv/bin/python chapters/ch10/surface_compare.py chapters/ch10/expected/trajectories/llm-tools-alternative-k20.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k20.jsonl --split test --block surfaces --out chapters/ch10/expected/surface-compare-k20.json > chapters/ch10/expected/surface-compare-k20.block.md
```

**What you should see** (record), query surface minus tool surface:

|  | Success | Queries per task (mean) | Context bytes per task (mean) |
| :---- | :---- | :---- | :---- |
| k = 3 | +0.001 [−0.011, +0.014] | −0.10 [−0.14, −0.05] | −83 [−105, −60] |
| k = 20 | +0.006 [−0.003, +0.016] | +0.02 [−0.02, +0.07] | −604 [−722, −488] |

**Which rank profiles the model named.** Read from the logs; nothing is sent:

```
.venv/bin/python chapters/ch10/analyze_query_distribution.py --split test --block profiles --trajectories chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-tools-alternative-k20.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k20.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k3-allprofiles.jsonl --out chapters/ch10/expected/profile-choice.json > chapters/ch10/expected/profile-choice.block.md
```

On the query surface at k = 3, the model named `hybrid_rrf` in 936 of 1,591 statements and `bm25_tuned` in 600. In the last column, a run on a description that listed every profile and said nothing about which ranked best, it named `bm25_weighted` in 310 of 1,766 statements and `bm25_title` in 280, and never `bm25_tuned`. That run was made on the earlier image with an older description, and is kept as it ran.

**The engine's own description.** With `<skills><schemas/></skills>` in `services.xml`, the container serves pages for agents on its search port: an index at `/skills/v1`, a page that tells an agent to query with YQL at `/search/`, and one page per schema. Fetch the two an agent following the index reads:

```
{ curl -s http://localhost:8080/skills/v1/schemas; printf '\n\n'; curl -s http://localhost:8080/skills/v1/schemas/product; } > chapters/ch10/expected/skill-vespa.md
```

It depends on the deployed package, not on the documents. As it ships, the file is 8,987 characters. The `explanation:` lines in `product.sd` and in the three offered profiles are copied into it as written; they change no field, matching or ranking.

**The model on the engine's description.** Four runs: the engine's page, and the same page generated with every `explanation:` line removed (`expected/skill-vespa-plain.md`, kept as fetched), on both question shapes. The book's two runs on the engine's page read an earlier version of it, 8,533 characters, in which the query-prefix sentence sat on the `title_embedding` field's line instead of the `@input query(q)` line:

```
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill-vespa.md --shape alternative --k 3 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-vespa-alternative-k3.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill-vespa.md --shape brands --k 3 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-vespa-brands-k3.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill-vespa-plain.md --shape alternative --k 3 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-vespa-plain-alternative-k3.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill-vespa-plain.md --shape brands --k 3 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-vespa-plain-brands-k3.jsonl
for f in llm-query-vespa-alternative-k3 llm-query-vespa-brands-k3 llm-query-vespa-plain-alternative-k3 llm-query-vespa-plain-brands-k3; do .venv/bin/python chapters/ch10/trajectory_lean.py builds/esci-us-hard-book-s42-kdd-v4/trajectories/$f.jsonl --out chapters/ch10/expected/trajectories/$f.jsonl; done
for f in llm-query-vespa-alternative-k3 llm-query-vespa-brands-k3 llm-query-vespa-plain-alternative-k3 llm-query-vespa-plain-brands-k3; do .venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/$f.jsonl --split test --out chapters/ch10/expected/trajectory-$f.json --block summary > chapters/ch10/expected/trajectory-$f.block.md; done
```

**What a task costs in prompt.** Counted from the lean logs, question by question, with no model call and no container:

```
.venv/bin/python chapters/ch10/cost_compare.py --tools chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl --query chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl --vespa chapters/ch10/expected/trajectories/llm-query-vespa-alternative-k3.jsonl --vespa-plain chapters/ch10/expected/trajectories/llm-query-vespa-plain-alternative-k3.jsonl --split test --block cost --out chapters/ch10/expected/cost-compare-alternative-k3.json > chapters/ch10/expected/cost-compare-alternative-k3.block.md
.venv/bin/python chapters/ch10/cost_compare.py --tools chapters/ch10/expected/trajectories/llm-tools-brands-k3.jsonl --query chapters/ch10/expected/trajectories/llm-query-brands-k3.jsonl --vespa chapters/ch10/expected/trajectories/llm-query-vespa-brands-k3.jsonl --vespa-plain chapters/ch10/expected/trajectories/llm-query-vespa-plain-brands-k3.jsonl --split test --block cost --out chapters/ch10/expected/cost-compare-brands-k3.json > chapters/ch10/expected/cost-compare-brands-k3.block.md
```

**What you should see** (records, `alternative`, k = 3; one pass each, so the success rates are not paired and no difference in success is claimed):

| Way of handing the model the engine | Success | Tokens per task | Cost per task |
| :---- | :---- | :---- | :---- |
| Tool surface | 0.911 ± 0.019 | 2,343 | $0.005 |
| Query surface, the chapter's description | 0.912 ± 0.019 | 5,143 | $0.010 |
| Query surface, the engine's page | 0.906 ± 0.019 | 9,342 | $0.019 |
| Query surface, the engine's page without its explanation lines | 0.901 ± 0.020 | 6,939 | $0.014 |

On `brands`, every oracle brand was named on 0.445 of the questions with the chapter's description, 0.237 with the engine's page and 0.164 without the explanation lines.

**What the owner still writes.** Three conventions this catalogue needs and its schema does not state are now `explanation:` lines in `product.sd` and the profiles: the query prefix on the `@input query(q)` lines of `semantic` and `hybrid_rrf`, the grouping limit `max(<N>)` on the `brand` field, and the search depth with its own parentheses after `or`:

```
userQuery() or {totalTargetHits:100}nearestNeighbor(title_embedding, q)        refused
(userQuery() or ({totalTargetHits:100}nearestNeighbor(title_embedding, q)))    accepted
```

For your own schema, run an agent once against the engine's description and read the statements the engine refused, and the ones that came back with less than they should have.

### Failure responses an agent can recover from

Nothing new to run. Every tool call returns a **status**, and the summary blocks above count them in their `tool statuses` row:

- `ok`: results came back.
- `over_constrained`: the agent's own condition removed everything; the same search without it has results.
- `filtered`: the seller boundary removed everything; the same search without it has results, and none of them are returned.
- `empty`: nothing matched, and removing the agent's condition does not help.
- `malformed`: the engine refused the request, or the action was not a valid call. The engine's message is passed to the model with the status.

The middle three are found by rerunning without one clause, and the reruns count in queries per task. On the query surface, the loop **wraps** the model's statement: its `where` goes in parentheses and the question's pool and the user's seller boundary are ANDed onto it. A `where` whose parentheses do not balance is refused before any request is sent.

**What you should see** in the blocks (records, 872 questions each):

| Run | `over_constrained` | `malformed` |
| :---- | :---- | :---- |
| Tool surface, k = 3 | 8 | 1 |
| Query surface, k = 3 | 38 | 1 |
| Query surface, k = 3, first hop's facts supplied | 54 | 1 |
| Query surface, k = 20 | 87 | 2 |

### Precision over recall: how many results to hand over

**Twenty results instead of three.** The model at k = 20 on both surfaces (the rules planner's k = 20 runs were made above), then three paired comparisons:

```
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface tools --shape alternative --k 20 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-tools-alternative-k20.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill.md --shape alternative --k 20 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-alternative-k20.jsonl
.venv/bin/python chapters/ch10/surface_compare.py chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-tools-alternative-k20.jsonl --split test --block k --out chapters/ch10/expected/k-compare-tools.json > chapters/ch10/expected/k-compare-tools.block.md
.venv/bin/python chapters/ch10/surface_compare.py chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k20.jsonl --split test --block k --out chapters/ch10/expected/k-compare-query.json > chapters/ch10/expected/k-compare-query.block.md
.venv/bin/python chapters/ch10/surface_compare.py chapters/ch10/expected/trajectories/rules-alternative-k3.jsonl chapters/ch10/expected/trajectories/rules-alternative-k20.jsonl --split test --block k --out chapters/ch10/expected/k-compare-rules.json > chapters/ch10/expected/k-compare-rules.block.md
```

**What you should see**, k = 20 minus k = 3:

|  | Success | Context bytes per task (mean) | Queries per task (mean) |
| :---- | :---- | :---- | :---- |
| Model, tool surface (record) | −0.006 [−0.018, +0.007] | +3,669 [+3,516, +3,830] | +0.00 [−0.04, +0.05] |
| Model, query surface (record) | −0.001 [−0.015, +0.013] | +3,148 [+3,011, +3,296] | +0.12 [+0.07, +0.17] |
| Rules planner (quality) | +0.001 [+0.000, +0.003] | +1,898 [+1,843, +1,955] | +0.00 [+0.00, +0.00] |

Twenty results change the answer by nothing these questions can see; they multiply the context.

**A stricter definition.** A task succeeds only if the answer is right *and* every product in the last search is a right answer. It needs no new run:

```
for f in rules-alternative-k3 rules-alternative-k20 llm-tools-alternative-k3 llm-tools-alternative-k20 llm-query-alternative-k3 llm-query-alternative-k20; do .venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/$f.jsonl --split test --success all-top-k --out chapters/ch10/expected/trajectory-$f-alltopk.json --block summary-alltopk > chapters/ch10/expected/trajectory-$f-alltopk.block.md; done
```

**What you should see:** from k = 3 to k = 20, the model on the tool surface falls from 0.626 to 0.335 and the rules planner from 0.735 to 0.411. This scores the precision of the list the planner read, not its pick, so a longer list fails it by construction.

### Grouping and aggregation as agent tools

**The `brands` questions.** Which brands other than the anchor's offer an alternative, and how many products each. The `group` tool appends `| all(group(brand) max(20) each(output(count())))` to the search; on the query surface the model writes such a clause itself:

```
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner rules --limit 872 --shape brands --k 3 --out chapters/ch10/expected/trajectories/rules-brands-k3.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface tools --shape brands --k 3 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-tools-brands-k3.jsonl
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill.md --shape brands --k 3 --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-brands-k3.jsonl
```

The scoring loop under *Where the failure sits* scores all three logs. The two model runs were the longest in the chapter.

**What you should see:**

|  | Brand recall | Brand precision | Every oracle brand named |
| :---- | :---- | :---- | :---- |
| Rules planner (quality) | 0.951 | 0.829 | 0.818 ± 0.026 |
| Model, tool surface (record) | 0.615 | 0.897 | 0.462 ± 0.033 |
| Model, query surface (record) | 0.670 | 0.905 | 0.445 ± 0.033 |

The model hands back a curated list, so its recall measures its curation, not the grouping.

### Permissions and eligibility when the agent acts for a user

**The seller boundary.** The loop applies Chapter 8's clause, `tenant_id in (...)`, taken from the user's identity and never from the planner, to every search, grouping and statement. `--tenant-from-anchor` runs every question inside the anchor's own seller; `--tenant-pair` uses two sellers, the anchor's and the oracle's seller with the most products in that question's oracle:

```
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner rules --limit 872 --shape alternative --k 3 --tenant-from-anchor --out chapters/ch10/expected/trajectories/rules-alternative-k3-tenant.jsonl
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/rules-alternative-k3-tenant.jsonl --split test --out chapters/ch10/expected/trajectory-rules-alternative-k3-tenant.json --block summary > chapters/ch10/expected/trajectory-rules-alternative-k3-tenant.block.md
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/rules-alternative-k3-tenant.jsonl --split test --out chapters/ch10/expected/trajectory-rules-alternative-k3-tenant.json --block boundary > chapters/ch10/expected/trajectory-rules-alternative-k3-tenant-boundary.block.md
.venv/bin/python chapters/ch10/agent_loop.py --split test --planner rules --limit 872 --shape alternative --k 3 --tenant-pair --out chapters/ch10/expected/trajectories/rules-alternative-k3-tenant-pair.jsonl
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/rules-alternative-k3-tenant-pair.jsonl --split test --out chapters/ch10/expected/trajectory-rules-alternative-k3-tenant-pair.json --block summary > chapters/ch10/expected/trajectory-rules-alternative-k3-tenant-pair.block.md
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/rules-alternative-k3-tenant-pair.jsonl --split test --out chapters/ch10/expected/trajectory-rules-alternative-k3-tenant-pair.json --block boundary > chapters/ch10/expected/trajectory-rules-alternative-k3-tenant-pair-boundary.block.md
nohup .venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill.md --shape alternative --k 3 --tenant-pair --out builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-alternative-k3-tenant-pair.jsonl > chapters/ch10/review/logs/tenant-pair-query.stderr 2>&1 &
```

Each `boundary` block reads the JSON its `summary` command wrote just before it. Once the background run has finished (or straight away, to read the book's log):

```
.venv/bin/python chapters/ch10/trajectory_lean.py builds/esci-us-hard-book-s42-kdd-v4/trajectories/llm-query-alternative-k3-tenant-pair.jsonl --out chapters/ch10/expected/trajectories/llm-query-alternative-k3-tenant-pair.jsonl
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/llm-query-alternative-k3-tenant-pair.jsonl --split test --out chapters/ch10/expected/trajectory-llm-query-alternative-k3-tenant-pair.json --block summary > chapters/ch10/expected/trajectory-llm-query-alternative-k3-tenant-pair.block.md
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/llm-query-alternative-k3-tenant-pair.jsonl --split test --out chapters/ch10/expected/trajectory-llm-query-alternative-k3-tenant-pair.json --block boundary > chapters/ch10/expected/trajectory-llm-query-alternative-k3-tenant-pair-boundary.block.md
.venv/bin/python chapters/ch10/surface_compare.py chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl chapters/ch10/expected/trajectories/llm-query-alternative-k3-tenant-pair.jsonl --split test --block tenant --out chapters/ch10/expected/tenant-compare-query-k3.json > chapters/ch10/expected/tenant-compare-query-k3.block.md
```

**What you should see:**

- **The anchor's seller only:** 0 of 872 questions have a right answer inside the boundary, because a product's seller is its normalized brand and the oracle is other brands. The rules planner meets `filtered` on 867 questions and succeeds on none. The run shows only how a planner reacts to `filtered`.
- **Two sellers:** every question is answerable, with a median of 0.214 of the oracle inside the boundary. The rules planner reads 0.952 ± 0.014, a floor the boundary raises because it is drawn from the oracle, not the cost or benefit of permissions.
- **The model, query surface, two sellers** (record): 0.912 ± 0.019, the same as without the boundary (+0.000 [−0.022, +0.022]), at +0.30 [+0.22, +0.37] statements per task.

`lookup` fetches one product by ID and takes no seller list, so a planner that knows an ID can fetch across the boundary. A production agent surface should close that path.

### Query-distribution shift: the agent's queries are not the shoppers'

**Shift A** describes the two query sets. It reads the logs and sends nothing:

```
.venv/bin/python chapters/ch10/analyze_query_distribution.py --split test --trajectories chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl --out chapters/ch10/expected/shift-a-tools.json --block shift > chapters/ch10/expected/shift-a-tools.block.md
.venv/bin/python chapters/ch10/analyze_query_distribution.py --split test --trajectories chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl --out chapters/ch10/expected/shift-a-query.json --block shift > chapters/ch10/expected/shift-a-query.block.md
```

**What you should see:** the model's queries have a median of 53 characters and 9 words on the tool surface and 63 characters and 10 words on the query surface, against 22 characters and 4 words for the shoppers'. Vocabulary overlap with the catalogue's titles is 0.999 and 0.998, against 0.960.

**Shift B** sends each agent query's words, its own conditions dropped, as the book's standard request for each of four profiles, inside the question's pool, next to the human query for the same question. Both runs go in the background and take about an hour each; let both finish, then re-render their blocks from the reports:

```
nohup .venv/bin/python chapters/ch10/analyze_query_distribution.py --split test --mode b --trajectories chapters/ch10/expected/trajectories/llm-query-alternative-k3.jsonl --out chapters/ch10/expected/shift-b-query.json --block shift-b > chapters/ch10/expected/shift-b-query.block.md 2> chapters/ch10/review/logs/shift-b-query.stderr &
nohup .venv/bin/python chapters/ch10/analyze_query_distribution.py --split test --mode b --trajectories chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl --out chapters/ch10/expected/shift-b-tools.json --block shift-b > chapters/ch10/expected/shift-b-tools.block.md 2> chapters/ch10/review/logs/shift-b-tools.stderr &
.venv/bin/python chapters/ch10/analyze_query_distribution.py --split test --mode b --from chapters/ch10/expected/shift-b-query.json > chapters/ch10/expected/shift-b-query.block.md
.venv/bin/python chapters/ch10/analyze_query_distribution.py --split test --mode b --from chapters/ch10/expected/shift-b-tools.json > chapters/ch10/expected/shift-b-tools.block.md
```

**What you should see** (record), query surface, NDCG@10 inside the pool:

| Profile | Agent wording | Human query | Agent minus human |
| :---- | :---- | :---- | :---- |
| `bm25_tuned` | 0.772 | 0.699 | +0.067 [+0.054, +0.080] |
| `semantic` | 0.783 | 0.735 | +0.047 [+0.036, +0.058] |
| `hybrid_rrf` | 0.787 | 0.730 | +0.054 [+0.043, +0.066] |
| `phased` | 0.789 | 0.735 | +0.051 [+0.040, +0.063] |

The agent's wording scores a few hundredths higher under every profile, and the order of the profiles barely moves.

### Tail latency and throughput under fan-out

**Per task.** The rules planner's log, timed by the loop, after a discarded warm-up pass. To make it yourself, run the first rules command under *Where the failure sits* twice and keep the second log:

```
.venv/bin/python chapters/ch10/eval_trajectory.py chapters/ch10/expected/trajectories/rules-alternative-k3.jsonl --split test --out chapters/ch10/expected/latency-rules.json --block latency --warmed-up > chapters/ch10/expected/latency-rules.block.md
```

**What you should see** (cost): 2.00 queries per task; latency per task p50 36.0 ms, p95 50.5 ms, max 71.4 ms; 18.5 ms per query.

**Fan-out and writes.** `fanout_latency.py` replays the rules planner's 1,744 requests with one, two and four loops at once, then again while a second process sends 200 partial updates per second. It runs in the background for about eight minutes; nothing else should query the container meanwhile:

```
nohup .venv/bin/python chapters/ch10/fanout_latency.py chapters/ch10/expected/trajectories/rules-alternative-k3.jsonl --split test --out chapters/ch10/expected/fanout-latency.json --block fanout > chapters/ch10/expected/fanout-latency.block.md 2> chapters/ch10/review/logs/fanout.stderr &
```

Run it alone, and start shift B only after it finishes.

**What you should see** (cost, one pass per cell):

| Loops at once | Update stream | p50 | p95 | p99 | Requests / s |
| :---- | :---- | :---- | :---- | :---- | :---- |
| 1 | no | 14.9 ms | 33.1 ms | 40.5 ms | 54.6 |
| 2 | no | 16.1 ms | 32.8 ms | 39.9 ms | 105.1 |
| 4 | no | 20.1 ms | 39.0 ms | 48.0 ms | 179.8 |
| 1 | yes | 14.5 ms | 33.2 ms | 41.0 ms | 55.6 |
| 2 | yes | 15.0 ms | 33.6 ms | 41.0 ms | 110.8 |
| 4 | yes | 18.9 ms | 38.7 ms | 47.8 ms | 185.9 |

### One trajectory, turn by turn

`agent_loop.py --from` renders one question from a log as a table and runs nothing:

```
.venv/bin/python chapters/ch10/agent_loop.py --split test --from chapters/ch10/expected/trajectories/llm-tools-alternative-k3.jsonl --question-id 19 --block trajectory > chapters/ch10/expected/trajectory-example-llm.block.md
```

**What you should see** for question 19, the envelopes, from the book's tool-surface log:

| Step | Tool | Status | Results |
| :---- | :---- | :---- | :---- |
| 1 | search | ok | B01D0OANU4, B08V352RY5, B016V06OYS |
| 2 | search | ok | B06VVLD2GL, B01N175R8R, B00P9YMKYG |
| 3 | lookup | ok | B01N175R8R |
| 4 | final | | answer: B01N175R8R |

The first search excluded `!(brand contains "EnveGuard")`, the word in the title; its results showed the brand on file, Aimoh, and the second search excluded `!(brand contains "Aimoh")`. A log of your own renders its own table.

## Comparing your run with the book's

`expected/` holds the output of every command above, exactly as it ran when the book was written. Four kinds of number are in there, and they behave differently:

- **The question set.** Counts come back exactly: the same build and threshold always give the same table.
- **Quality numbers from the rules planner.** A run against the same container gives the same answers. A new feed builds the HNSW graph slightly differently, which can move a few answers; how far was not measured for this chapter.
- **Records from the model.** A rerun of a model command gives a different log and somewhat different numbers, even with the same key and settings. Every comparison computed from your logs is then yours, not the book's.
- **Cost numbers.** Feed and bootstrap timings, per-task latency and fan-out. These describe one machine on one day (an Apple M4 Pro, Docker with 4 CPUs / 10 GB). Yours will differ, and that is expected. Model time is the provider's, not your machine's.

After a run, `git diff chapters/ch10/expected/` shows every difference.

## If something goes wrong

**`vespa-book runs vespaengine/vespa:8.751.13, not vespaengine/vespa:8.788.13`** — the container left by an earlier chapter runs the older image, which refuses this chapter's package. Run `./bootstrap.sh ch10 --fresh`. The catalogue's index lives inside the container, so the new one is fed from the beginning.

**A command stops and names `build_multihop_set.py`** — the question file does not exist yet. The bootstrap does not build it; run the first command under *Retrieval inside a reasoning loop*.

**A model command stops before its first question and names `OPENAI_API_KEY`** — the key is in neither the environment nor a `.env` file at the repository root. You do not need it to reproduce the chapter's numbers; the scoring commands read the book's logs.

**Every model call fails with the same error** — each question's line on stderr reads `ERROR`, followed by the HTTP status and the API's message. Two causes to know: a `temperature` in the request (this model accepts only its default), and the API's strict structured-output mode, which refuses the action's shape. The loop as shipped sends neither.

**A model reply comes back empty** — the loop asks once more. If the second reply is empty too, it records `planner_error` for that question and moves on.

**`token recognition error at: '&'`** — the model joined two conditions with `&&`. YQL joins conditions with `and`. The status is `malformed`, and the model is handed the message.

**`the condition's parentheses do not balance`** — the tool refused a `where` before sending it, because one extra `)` would close the parenthesis the loop puts around the condition.

**`Expected 'query(q)' to be a tensor, but it is a string`, or `requires a tensor rank feature named 'query(q)'`** — on the query surface, a vector search was sent under a keyword-only rank profile, or without its query vector. A statement with `nearestNeighbor(title_embedding, q)` needs `input.query(q)` and a profile that declares it.

**`group(title)` is refused** — `title` is an indexed text field, not an attribute, and grouping reads attributes. The description says which fields are attributes.

**A grouping returns exactly ten brands** — without `max(<N>)`, a grouping returns ten groups however many match, and no error says so.

**The lean command says there is no full log** — you did not run that model command; the book's lean copy is left as it is, and the scoring reads it.

**A background run's output is empty or incomplete** — it has not finished. Watch its stderr file under `chapters/ch10/review/logs/` until it stops growing, then run the commands that read its output.

**Fan-out or shift B numbers look noisy** — something else was querying the container. Run them alone, one after the other.

**The deploy or feed fails, or Vespa stops responding partway** — check that Docker really has 4 CPUs and 10 GB. Every run behind the book used exactly that, so too little memory is the first thing to rule out.

**The container fails to start because a port is already allocated** — something else on your machine is using port 8080 or 19071. Stop it, or stop the other Vespa container, then rerun with `--fresh`.

## Next

Every measurement in this chapter was taken on one machine, with at most four agent loops at once. Chapter 11 keeps the same application and asks what changes when it has to serve many callers at once, across a cluster, while the catalogue keeps changing underneath them.
