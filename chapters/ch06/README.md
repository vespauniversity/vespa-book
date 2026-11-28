# Chapter 6 — Multi-stage ranking with a learned model

Every measured number below names the file it came from, or is repeated from a block that does.

This chapter takes chapter 5's fused first phase as it is and asks whether a small learned model, reading the many rank features the engine can compute for every candidate, can order those candidates better than the hand-written formula — the standard way an online search system adds a second ranking phase. It asks, in order: what the engine can compute for a candidate and how a log of it is made; how a ranking model is learned from that log; whether the learned second phase beats the first phase alone, on the judged products and over everything a query retrieves; what the model actually reads, and so why its gain is the size it is; which shape of model to serve and where that choice is made; what the second phase costs; and what its score looks like on one query.

*Reader-facing from here to the line; author-facing after it.*

## The scenario

A shopper types `running shoes`. Chapter 5 left you with one request that retrieves through both arms at once — the keyword arm chapter 3 tuned and the vector arm chapter 4 built — and a first phase that scores every candidate the two arms found with one cheap formula, `lexical / (1 + lexical) + vector`: chapter 3's tuned BM25 sum with its two bonuses, squashed under one, plus the vector closeness, which never exceeds one (`chapters/ch05/README.md`, *One request through both arms, and three ways of turning its two scores into one order*). That formula was written by hand, and so was everything inside `lexical`: chapter 3 turned three knobs, one section each — extra fields with their weights (*Scoring on more fields than the title*), BM25's saturation on short titles (*Term saturation and length normalisation on short titles*) and a bonus for a title that holds every query word (*Rewarding a title that matches every query word*), all in `chapters/ch03/README.md`.

Three knobs is about as many as a person can turn and measure one at a time. The engine, meanwhile, can say far more about each candidate than those two numbers: how much of the query the title covers, how early in the title the words appear, whether they sit side by side, whether the bullets or the brand match, how close the vectors are. Each of those is a number the engine computes on demand, and nobody turns a knob for each one.

The standard answer in an online search system is to stop hand-writing the order and learn it: record those numbers for products whose relevance is known, train a small model on the record, and let the model score the best candidates in a second phase that runs after the cheap first one. The question this chapter puts to the data: on this catalogue, how much does such a learned second phase win over the hand-written first phase — and if it does not win by much, is that the method or the data?

## What this chapter shows

- *What the engine can compute for a candidate, and the log that records it* — The engine computes fifty text features for every judged query–product pair, and the log holds every judged pair of all three splits, each one a candidate this chapter's own request retrieves. <!-- C6 -->
- *Learning a second phase from the log* — Offline, trees of three leaves are as deep as this log supports, and training twice on the same log with the same seed writes the same file, byte for byte. <!-- C3 --> <!-- C9 -->
- *The learned second phase against the first phase alone* — The model learns: on the judged products alone it beats the first phase, real, on both splits; over the four hundred candidates a query actually retrieves it reads inside the noise on both splits, on validation at its edge — the bracket's lower end a thousandth below zero — and recall@100 does not move. <!-- C1 --> <!-- C2 -->
- *What the model reads, and why the gain is small* — Most of what the model uses is the vector closeness and the title's completeness, signals the first phase already scores: a text-only model on this catalogue mostly re-learns its own baseline. <!-- C4 -->
- *The shape, chosen in the engine* — No shape rescues it: every shape tried reads inside the noise in the engine, the shape picked offline is not the one served, and the served shape is 3 × 100. <!-- C3 -->
- *What the second phase costs* — The second phase's cost is small: on validation 30.8 ms at p50 against the first phase's 31.1 ms, inside the first phase's own pass-to-pass spread; on test about 3 ms higher than the first phase at p50 (33.5 against 30.6 ms); and the index this chapter's package holds settles at 932 MB. <!-- C5 -->
- *One query under both profiles* — On `running shoes` the model's score is the order, on a scale of its own beside the first phase's two signals, and two products that differ only by colour tie. <!-- C8 -->

## Before you start

Both entrances need what chapter 5 already listed, plus one requirement group:

- A container runtime that speaks the Docker Engine API — Docker Engine, Docker Desktop, Rancher Desktop or Podman — with **4 CPUs and 10 GB** given to its VM (`docs/pins.md`) — the reference condition every cost figure below is measured under, on Rancher Desktop.
- The Vespa CLI, pinned at **8.562.17** (`docs/pins.md`), against the server image `vespaengine/vespa:8.751.13` — the image this chapter's numbers were taken on; the state block below prints the image it ran on, and a newer image runs the same commands and may give other numbers.
- Python **3.11.13**, available to build the venv `bootstrap.sh` creates.
- Network access to Hugging Face — needed the first time a corpus build is made (this chapter's corpus build, `esci-us-hard-book-s42-kdd-v4`, is the one chapters 2 through 5 used) and the first time the embedder's own weights are fetched: `BAAI/bge-small-en-v1.5` at commit `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a` (`docs/pins.md`).
- A clone of this repository.

**The `ml` requirement group.** This chapter trains a model, so its `chapter.toml` asks for a third group of Python packages beside chapter 5's `base` and `embed`: `ml`, whose lock file pins LightGBM 4.7.0 — the library that trains the model — and numpy 2.4.6, with the packages they depend on and the ONNX conversion packages the group also carries, which this chapter does not use (`docs/pins.md`, `shared/requirements/lock/ml.txt`). `bootstrap.sh`'s first step installs every group the chapter names that the venv does not already hold at its pinned versions, on both entrances — a venv that came from chapter 5 gets `ml` added when you run `./bootstrap.sh ch06`. Nothing in the deployed application needs it: Vespa reads the trained model files itself.

This chapter's own entrance-specific requirement: **coming from chapter 5**, a container already running chapter 5's schema, 101,341 documents, and `title_embedding` populated (`chapters/ch05/README.md`'s exit state — `documents 101341`, `embedders embedder=BAAI/bge-small-en-v1.5@5c38ec7c`). **Starting here**, nothing beyond the list above.

The quality measures this chapter reports (ndcg@10, recall@10 and @100, mrr) and ESCI's relevance grades are explained in chapter 3; embeddings and `closeness` in chapter 4; rank phases, `match-features`, `rerank-count` and the union request in chapter 5.

The application package is `app/`: chapter 5's package unchanged, plus six rank profiles — `features`, `first_stage`, `ltr_text` and three more shapes of the same model, `ltr_text_3x50`, `ltr_text_3x200` and `ltr_text_grid` — and four trained model files under `app/models/` (`ltr_text.json`, `ltr_text_3x50.json`, `ltr_text_3x200.json`, `ltr_text_grid.json`). No field and no component is added. The model files are shipped, so if you skip the training commands you still deploy a working package; each profile is explained in the section that first needs it.

### Coming from chapter 5

```
./bootstrap.sh ch06
```

Against the container chapter 5 left running, this deploys this chapter's package, which adds rank profiles and model files but no field. Bootstrap's end-of-step check (`requires_field = "title_embedding"`, the same rule as chapters 4 and 5) finds the field already present and skips feeding; its `5/5 documents` step prints `skip  101341 documents in the index, title_embedding present`, so the whole run is a redeploy with nothing to feed (`review/bootstrap-continue.txt`). <!-- C7 --> The deploy prints the same disk-access warning about `document-summary context` that chapter 5's did; that summary is chapter 5's, unchanged, and the warning is expected. The recorded run's venv step prints `skip  group ml already at pinned versions`, because the venv it was recorded on already carried the group; a venv built for chapter 5 alone gets `do` on that line instead.

### Starting here

```
./bootstrap.sh ch06 --fresh
```

From nothing — no venv, no container — this builds the venv with all three groups, brings up a fresh container, deploys this chapter's package, and feeds the whole catalogue once, computing every title vector as it is written, exactly as chapters 4 and 5 did: 101,341 documents, 0 failed, in 8m 33s at 197 docs/s (`expected/feed.json`, `review/bootstrap-fresh.txt` — that transcript's run found the venv already built) — Apple M4 Pro, a 4 CPU / 10 GB container VM (Rancher Desktop), one run; your machine will differ. <!-- C7 --> The first time it runs on a machine with no corpus build on disk, it first builds the corpus from the Hugging Face dataset, exactly as chapter 5 describes in *Starting here*; this chapter reports no time for that path.

- `expected/feed.json` — written only by the fresh entrance (the bootstrap's own feed report); the continuation entrance never writes it.

Both entrances end in the same state. <!-- C7 --> Quoted from `review/bootstrap-continue.txt` (`review/bootstrap-fresh.txt` agrees, field for field):

```
== at the start of ch06
   build      builds/esci-us-hard-book-s42-kdd-v4
   image      vespaengine/vespa:8.751.13
   documents  101341
   embedders  embedder=BAAI/bge-small-en-v1.5@5c38ec7c
```

- `review/bootstrap-{continue,fresh}.txt` — the two entrances as they ran.

Chapter 5's `product.sd` is not rewritten, only added to — the same rule as before: its field names follow ESCI's columns minus the `product_` prefix, one shortened (`bullets`).

## What the engine can compute for a candidate, and the log that records it

*The engine computes fifty text features for every judged query–product pair, and the log holds every judged pair of all three splits, each one a candidate this chapter's own request retrieves.* <!-- C6 -->

**Why a log comes first.** To learn an order, a model needs examples: for a query, a set of products whose relevance is known, and for each product the numbers the engine would have in hand when it ranks it. Chapter 3's judgements give the first half. This section produces the second.

**Rank features.** For `running shoes` and the title "Mens Running Shoes Non Slip Athletic Walking Blade Type Sneakers White", chapter 5's first phase uses two numbers: the tuned BM25 sum and the vector closeness. But the engine can say much more about that pair, each in a number of its own: both query words are in the title; they are next to each other, in the query's order; they come near its start, second and third; the title has eleven words, of which the query covers two; and, field by field, whether the brand, the bullets or the description match too. Each such number is a **rank feature**: a value Vespa computes for one candidate against one query, on the content node, while the candidate is being ranked. Chapter 3's `bm25(title)` and `fieldMatch(title).queryCompleteness` were rank features; so is chapter 4's `closeness`. They exist so a ranking expression can be written in terms of them — and so a model can be trained on them instead of a person picking two.

**The `features` profile** (`app/schemas/product/features.profile`) is not a ranker; it is the profile a log is taken through. It inherits `hybrid_rrf` from chapter 5, so its first phase, its `lexical` and its `vector` are chapter 5's expressions — with BM25's field-length averages pinned, as *Pinning BM25's average field length* below explains — and adds a `match-features` block naming fifty features, which the engine computes for every candidate it hands back and returns beside it. A profile computes only what its `match-features` names, and every name costs work on every candidate, so the list is a choice. It falls into five families, read from the deployed profile:

- **four BM25 scores, one per text field** — `title_score`, `bullets_score`, `description_score`, `brand_score`, each a small function over `bm25(<field>)`. `bm25(title)` keeps chapter 3's k1 0.6, inherited from `bm25_tuned`. Chapter 3 found that adding the other fields to a hand-written sum lost (*Scoring on more fields than the title*); a model may still find a use for them that a fixed weight could not, so they are offered, separately.
- **Vespa's four `native*` aggregates** — `nativeRank` (chapter 2's starting score, explained in chapter 3), and its three parts: `nativeFieldMatch` (how well the query terms match in the fields), `nativeProximity` (how close together they sit) and `nativeAttributeMatch` (matches in attribute fields).
- **`fieldMatch` on the title — the aggregate and twenty-three of its sub-signals — and three on the description** — `fieldMatch` lines a query up against a field and reports the alignment in detail. The bare `fieldMatch(title)` is the overall match score its parts make up; the parts include `completeness` (how much of the query and of the field the match covers, combined), `queryCompleteness` (the share of query words found — chapter 3's bonus), `fieldCompleteness` (the share of the field the match covers), `earliness` (how near the start), `proximity` and `orderness` (adjacent, and in the query's order), `gaps`, `head` and `tail` (words skipped and words before and after), occurrence counts, `significance` (how rare, and so how telling, the matched query words are), and the rest. A title like the one above, with both words side by side at the start, scores well on nearly all of them; "Shoes for Running, Trail" scores differently on order and proximity with the same two words. `fieldMatch` is one of Vespa's costlier features and the title is the field chapter 3 found carries the signal, so the title gets the full set and the long description only `completeness`, `proximity` and `earliness`.
- **element, similarity and match indicators** — `elementCompleteness(bullets)`: the bullets are an array of short strings, and this asks how completely the best single bullet matches, rather than the bullets run together; `textSimilarity(title)`: a cheaper relative of `fieldMatch` with five parts (`score`, `proximity`, `order`, `queryCoverage`, `fieldCoverage`); `matches(title)`, `matches(bullets)`, `matches(description)`, `matches(brand)`: whether the field matched at all, 1 or 0; and `queryTermCount`, how many words the query has.
- **the first phase's own two signals** — `lexical` and `vector`, exactly as chapter 5 defines them. A learned second phase that could not see what the first phase already knows would have to rediscover it.

**The feature log.** A **feature log** is a table with one row per judged query–product pair and one column per feature, plus the columns that identify the row: the query, the product, its label, and whether the request retrieved it. `features_log.py` builds it: for each query of a split, it sends chapter 5's union request (`userQuery() or nearestNeighbor(...)`) to the `features` profile, restricted to the products judged for that query, and reads the fifty features back for every one. The rows are written to `builds/<build>/features/features-<split>.csv` (a build artefact, regenerated by this command and not kept in the repository); the report under `expected/` records the counts and the CSV's checksum.

**Rerank mode.** Restricting a query to the products judged for it is what this book calls **rerank mode**: the engine is asked to score only those ids (Vespa's `recall` parameter), so every row in the log is a pair whose relevance is known, and the log never fills up with the thousands of unjudged products a query also matches. The opposite, **retrieval mode**, runs the query against the whole index — what a shopper's search does, and what chapters 3 to 5 measured. Restricting to judged ids does not make a product a candidate: the union request still has to retrieve it, and the tool reports how many pairs the union request found.

**The labels.** Every row's label is ESCI's own grade for the pair — Exact, Substitute, Complement or Irrelevant, explained in chapter 3 — and the model is trained toward the same gains the book's ndcg@10 gives them (Exact 1.0, Substitute 0.1, Complement 0.01, Irrelevant 0). The rule chapter 5 kept holds here too: the model learns from the train split only, validation is where choices are made, and test is read once, at the end, with the choice already made.

```
.venv/bin/python chapters/ch06/features_log.py --split train --out chapters/ch06/expected/features-train.json
```
- `expected/features-train.json` — the train split's log report; the CSV under `builds/`.

```
.venv/bin/python chapters/ch06/features_log.py --split validation --out chapters/ch06/expected/features-validation.json
```
- `expected/features-validation.json` — the validation split's.

```
.venv/bin/python chapters/ch06/features_log.py --split test --out chapters/ch06/expected/features-test.json
```
- `expected/features-test.json` — the test split's. Nothing is trained on it; the engine's test rows below never read this log at all.

```
.venv/bin/python chapters/ch06/features_log.py --from chapters/ch06/expected/features-train.json chapters/ch06/expected/features-validation.json chapters/ch06/expected/features-test.json --block features-log > chapters/ch06/expected/features-log.block.md
```
- `expected/features-log.block.md` — the three reports as one table, printed without querying anything.

Printed by `features_log.py --block features-log` (quality — a reader's run reproduces the counts). The checksum is of the CSV. Its `vector` column can move in the thousandths between containers, because which neighbours the vector arm's HNSW graph finds depends on the graph each feed builds — chapter 5's caveat; its five BM25-based columns do not, for the reason the paragraph after the block gives:

```
| split | queries | pairs | retrieved-by-union | E | S | C | I | columns | sha256 |
|---|---|---|---|---|---|---|---|---|---|
| train | 1,715 | 35,019 | 35,019 | 15,300 | 12,174 | 1,762 | 5,783 | 54 | 27666de114f1 |
| validation | 735 | 14,926 | 14,926 | 6,874 | 5,131 | 746 | 2,175 | 54 | 6b5f72e7b4f4 |
| test | 1,050 | 21,503 | 21,503 | 9,145 | 7,459 | 1,055 | 3,844 | 54 | 14669306f52f |
```

(`expected/features-log.block.md`.) The log has fifty-four columns — four that identify the row and the fifty features — and every judged pair of every split is in it; the `retrieved-by-union` column equals `pairs` on all three rows, so every pair the model learns from or is checked on is a candidate this chapter's own request retrieves. <!-- C6 -->

**Pinning BM25's average field length.** BM25 scores a match in a field against how long that field usually is: `running shoes` in a five-word title counts for more than the same two words in a forty-word one, and "usually" is the field's average length in words, which the engine keeps per field on the content node — the `averageFieldLength` behind every `bm25(field)`. Over the first 100,000 documents written it is a plain mean; from then on the engine keeps it as a moving average that weights the latest arrivals. This catalogue holds 101,341 products, so the four averages follow the order in which the documents were written, and a feed does not write them in the same order twice. Two feeds of the same catalogue can therefore leave the five BM25-derived columns of the log — the four field scores and `lexical` — apart by amounts a model of trees notices: the next section's model splits each feature at a threshold, and a log whose values cross a threshold trains a different model.

So the `features` profile, and `first_stage`, the baseline the model is compared against, do not let the engine work the averages out. Each sets them in a `rank-properties` block — the same block chapter 3 set `bm25(title)`'s k1 in — with the entry `bm25(<field>).averageFieldLength`, to the values the engine computed on one feed of this catalogue, written to the engine's last digit at the top of `app/schemas/product/features.profile` and in the `first_stage` listing further down; `ltr_text` and its shapes inherit them. The five BM25-derived columns of a log taken on this catalogue and build are then the same on every feed; only `vector` can still move, chapter 5's caveat. The lesson is not this catalogue's alone: a model trained on logged scores has to see the same statistics when it serves, so either pin them, as here, or take the log on the cluster that serves.

## Learning a second phase from the log

*Offline, trees of three leaves are as deep as this log supports, and training twice on the same log with the same seed writes the same file, byte for byte.* <!-- C3 --> <!-- C9 -->

**Why a model rather than another knob.** Fifty columns are too many to weigh by hand the way chapter 3 weighed three. A model can try every combination the log supports and keep what orders the judged products better — which is what this section trains.

**Learning to rank, and what lambdarank learns.** Take the judged products for `running shoes` in the train log. A ranking model scores each; sorting by the scores gives an order. Where an Exact product sits below an Irrelevant one, the pair is misordered, and training pushes the two scores apart in the right direction. **Lambdarank** — the objective this chapter trains with — weights each such push by how much ndcg@10 would change if the two products swapped places: an Exact product at position 12 and an Irrelevant one at position 3 is a large push, because swapping them moves the top ten a lot; two products both far below the top ten are hardly pushed at all (`train_ltr.py` sets LightGBM's `lambdarank_truncation_level` to 10, so only pairs that touch the top ten count). That makes the model's training target the same ruler the book measures with: ndcg@10, with ESCI's gains.

**A gradient-boosted decision tree, its leaves and its rounds.** The model is a **gradient-boosted decision tree** (GBDT), trained with LightGBM. One tree asks a few yes-or-no questions about a candidate's features — "is `vector` above 0.80?", "is `fieldMatch(title).completeness` above 0.9?" — and each final answer, a **leaf**, holds a number. A tree with three **leaves** asks two questions. The second tree is trained on what the first got wrong, the third on what the first two still got wrong, and so on; each added tree is one **round**, and a candidate's score is the sum of the numbers its features land on in every tree. `3 × 100` means a hundred trees of three leaves each. More leaves let one tree combine more conditions; more rounds let the trees correct each other longer; both let the model fit the train log more closely, which is good up to the point where it fits pairs it will never see again.

**The offline grid.** To choose a shape without touching test, `train_ltr.py --grid` trains sixteen shapes — 3, 7, 15 or 31 leaves, times 100, 200, 300 or 800 rounds — on the train log and scores each with LightGBM's own ndcg@10 over the validation log's judged pairs. That is an **offline** score: the model reorders each query's judged products, never the engine's retrieved candidates. **Offline is not the engine**: in the engine, the model reorders the four hundred candidates a query retrieves, most of them never judged, and a shape that sorts judged pairs best is not guaranteed to sort those best. *The learned second phase against the first phase alone* and *The shape, chosen in the engine* test exactly that.

**The seed.** LightGBM is run with `seed` 42 and its `deterministic` mode, so the same log and the same command produce the same model file. The training commands below write the four model files the package ships, overwriting the ones in `app/models/`; with the same log, they write the same bytes.

```
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 100 --out chapters/ch06/expected/train-text.json --model-out chapters/ch06/app/models/ltr_text.json
```
- `expected/train-text.json`, `app/models/ltr_text.json` — the served model, 3 × 100: its columns, seed, shape, offline validation score and the model file's checksum. `--model second` means every logged feature, here all fifty.

```
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 50 --out chapters/ch06/expected/train-text-3x50.json --model-out chapters/ch06/app/models/ltr_text_3x50.json
```
- `expected/train-text-3x50.json`, `app/models/ltr_text_3x50.json` — the same model with fifty trees.

```
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 200 --out chapters/ch06/expected/train-text-3x200.json --model-out chapters/ch06/app/models/ltr_text_3x200.json
```
- `expected/train-text-3x200.json`, `app/models/ltr_text_3x200.json` — with two hundred.

```
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --grid --out chapters/ch06/expected/train-text-grid.json --model-out chapters/ch06/app/models/ltr_text_grid.json
```
- `expected/train-text-grid.json`, `app/models/ltr_text_grid.json` — the sixteen-shape grid and the model at the shape it chose. The longest of the training commands: it trains sixteen models.

```
.venv/bin/python chapters/ch06/train_ltr.py --from chapters/ch06/expected/train-text-grid.json --block grid > chapters/ch06/expected/train-text-grid.block.md
```
- `expected/train-text-grid.block.md` — the grid as a table, printed from the report.

Printed by `train_ltr.py --block grid` (quality — offline, on the validation log's judged pairs; a reader's run with the same log reproduces it):

```
| leaves | rounds | validation ndcg@10 (offline) | chosen |
|---|---|---|---|
| 3 | 100 | 0.7452 |  |
| 3 | 200 | 0.7449 |  |
| 3 | 300 | 0.7467 | * |
| 3 | 800 | 0.7414 |  |
| 7 | 100 | 0.7435 |  |
| 7 | 200 | 0.7405 |  |
| 7 | 300 | 0.7390 |  |
| 7 | 800 | 0.7359 |  |
| 15 | 100 | 0.7411 |  |
| 15 | 200 | 0.7403 |  |
| 15 | 300 | 0.7394 |  |
| 15 | 800 | 0.7305 |  |
| 31 | 100 | 0.7416 |  |
| 31 | 200 | 0.7403 |  |
| 31 | 300 | 0.7353 |  |
| 31 | 800 | 0.7257 |  |
```

(`expected/train-text-grid.block.md`.) Offline, the grid picks three leaves and three hundred rounds, a hair above 3 × 100 (third row against the first); deeper trees and longer runs fall, down to 31 × 800 in the last row. <!-- C3 --> These are offline scores, four decimals, with no bracket: they decide nothing about the engine, which the next sections measure.

**Training reproduces its file.** Run the same training twice on the same log and the two model files come out byte-identical: with the fixed seed and the same log, training gives the same model, file for file. <!-- C9 --> A log that differs, even in the seventh decimal, can give a different file: trees split at thresholds, and a value that crosses one sends a pair down the other branch. Whether it does depends on where the thresholds fall, so such a log can give a different file for one shape and the same file for another. With the averages pinned, a log taken on this catalogue and build has the same BM25 columns as the shipped log, so your files should match the shipped ones; where your `vector` column has moved in the thousandths, they may not. What matters is not the file but the scores the next sections measure.

**The `ltr_text` profile** (`app/schemas/product/ltr_text.profile`) serves the 3 × 100 model as a second phase:

```
rank-profile ltr_text inherits features {
    function ltr_score() {
        expression: lightgbm("ltr_text.json")
    }

    match-features {
        lexical
        vector
        ltr_score
    }

    second-phase {
        rerank-count: 400
        expression: ltr_score
    }

    global-phase {
        rerank-count: 0
        expression: secondPhase
    }
}
```

Line by line:

- `inherits features` — the profile the log was taken through, so the features the model reads are computed by the very definitions that produced the log, and the first phase — chapter 5's `lexical / (1 + lexical) + vector`, inherited through `features` from `hybrid_rrf` — is unchanged. The same candidates reach the model that reached the first phase.
- `lightgbm("ltr_text.json")` — Vespa reads LightGBM's own JSON dump of the trees from the package's `app/models/` directory and evaluates it on the content node. The model refers to its inputs by name, and each name must be a rank feature or function this profile can compute — which is why the log's columns are the profile's `match-features` names, character for character.
- `second-phase { rerank-count: 400 }` — the first phase scores every candidate; the model then rescores the 400 the first phase ranks highest, on the content node that holds them. Four hundred is the depth this chapter's measurements retrieve and return (`--hits 400` below), so in retrieval mode every hit a query returns has been scored by the model; nothing beneath the first phase's top 400 is seen by it. This chapter runs one content node; with several, each would rescore its own top 400.
- `global-phase { rerank-count: 0, expression: secondPhase }` — `hybrid_rrf`'s reciprocal-rank-fusion global phase would otherwise run after the model and decide the final order; zero candidates and `secondPhase` turn it off, so the order a query sees is the model's.
- `match-features { lexical vector ltr_score }` — three numbers returned with every hit, so a result shows what the first phase's two signals and the model each said about it; *One query under both profiles* reads them.

The three shape profiles, `ltr_text_3x50`, `ltr_text_3x200` and `ltr_text_grid`, are this profile with a different model file and nothing else, so a difference between them is the model's.

Deploy the package again, now carrying the model files you trained:

```
vespa deploy --wait 300 chapters/ch06/app
```

Writes nothing under `expected/`. The CLI prints `Success: Deployed 'chapters/ch06/app' with session ID <n>` — the line the bootstrap's own deploy printed (`review/bootstrap-continue.txt`) — then the same disk-access warning as the bootstrap's, and waits for the deployment to converge. If you skipped the training commands, this redeploys the shipped files the bootstrap already deployed, and nothing changes.

## The learned second phase against the first phase alone

*The model learns: on the judged products alone it beats the first phase, real, on both splits; over the four hundred candidates a query actually retrieves it reads inside the noise on both splits, on validation at its edge — the bracket's lower end a thousandth below zero — and recall@100 does not move.* <!-- C1 --> <!-- C2 -->

**Why two modes.** The model was trained, and chosen, on judged pairs. A shopper's search is not restricted to judged pairs: the request retrieves through both arms, the first phase picks four hundred, and the model orders those. So the question is asked twice — once in rerank mode, where the engine orders only the judged products of each query (the task the model was trained on), and once in retrieval mode, over everything the request retrieves (the task a shopper's search is).

**The baseline, `first_stage`** (`app/schemas/product/first_stage.profile`):

```
rank-profile first_stage inherits hybrid_rrf {
    rank-properties {
        bm25(title).averageFieldLength: 17.44063547195666
        bm25(bullets).averageFieldLength: 101.3920608535558
        bm25(description).averageFieldLength: 77.84374896455833
        bm25(brand).averageFieldLength: 1.454900981125598
    }

    global-phase {
        rerank-count: 0
        expression: firstPhase
    }
}
```

It is chapter 5's `hybrid_rrf` with its global phase turned off: the same union, the same first phase, and the first phase's score as the final order. The `rank-properties` block pins BM25's four average field lengths to the same values the `features` profile pins (*What the engine can compute for a candidate, and the log that records it*), so the baseline scores BM25 with the statistics the model was trained on. Chapter 5's reciprocal-rank-fusion global phase is turned off rather than kept as the baseline because `ltr_text` turns it off too: the two profiles differ in exactly one thing, the learned second phase, so any difference between them is the model's.

**Retrieval mode, depth 400.** Every evaluation in this section asks for 400 hits, so the vector arm asks for 400 neighbours too, and ndcg@10, recall@10, recall@100 and mrr are read from the top of what comes back. Each runs the whole query set once and discards it, then three measured passes; the quality figures come from the first measured pass, the latencies from all three. These are the long commands of the chapter, four passes over the query set each.

```
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking first_stage --hits 400 --label first_stage --block headline --out chapters/ch06/expected/validation-first_stage.json > chapters/ch06/expected/validation-first_stage.block.md
```
- `expected/validation-first_stage.json`, `expected/validation-first_stage.block.md` — the first phase alone, validation.

Printed by `evaluate.py --block headline` (quality — a reader's run reproduces them, within the few thousandths the HNSW graph moves between containers):

```
| measurement | value |
|---|---|
| ndcg@10 | **0.482** |
| recall@10 | 0.332 |
| recall@100 | 0.691 |
| mrr | 0.778 |
```

```
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text --hits 400 --label ltr_text --block headline --out chapters/ch06/expected/validation-ltr_text.json > chapters/ch06/expected/validation-ltr_text.block.md
```
- `expected/validation-ltr_text.json`, `expected/validation-ltr_text.block.md` — the learned second phase, validation.

```
| measurement | value |
|---|---|
| ndcg@10 | **0.489** |
| recall@10 | 0.331 |
| recall@100 | 0.692 |
| mrr | 0.786 |
```

**On brackets.** Every bracket below is worked out as chapters 3 to 5 explain it: the per-query differences are resampled 2,000 times and the middle 95% of the resampled means is kept. When that range stays on one side of zero the difference is **real**; when it straddles zero, this many queries cannot rule out that the true difference is nothing, and it is called **inside the noise** — which is not the same as small. A reading inside the noise whose bracket ends within a thousandth of zero is called **at the edge of the noise**: inside, only just — the tool prints one verdict, and another resampling or another feed could print the other.

```
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-vs-first-stage.block.md
```
- `expected/compare-validation-vs-first-stage.block.md` — every validation row against `first_stage`, per query; printed from the reports, querying nothing. It reads the three shape reports *The shape, chosen in the engine* produces, so in running order it comes after them (the run sheet under *Notes*).

Printed by `compare.py --block comparison` (quality):

```
ltr_text         ndcg@10 +0.008 [-0.001, +0.016], inside the noise   recall@100 +0.001 [-0.004, +0.007], inside the noise
ltr_text_3x50    ndcg@10 +0.007 [-0.001, +0.014], inside the noise   recall@100 -0.001 [-0.007, +0.005], inside the noise
ltr_text_3x200   ndcg@10 +0.007 [-0.002, +0.015], inside the noise   recall@100 -0.004 [-0.009, +0.002], inside the noise
ltr_text_grid    ndcg@10 +0.006 [-0.003, +0.014], inside the noise   recall@100 -0.005 [-0.011, +0.001], inside the noise
```

(`expected/compare-validation-vs-first-stage.block.md`, first row; the other three rows are the shapes *The shape, chosen in the engine* deploys, and are read there.) On validation, the learned second phase reads 0.489 against the first phase's 0.482, +0.008 [−0.001, +0.016]: at the edge of the noise — the tool calls it inside, and the bracket's lower end is one thousandth below zero. <!-- C1 -->

The same two profiles on test, read once, with the 3 × 100 model this chapter serves (why that shape, and why test is not read for the others: *The shape, chosen in the engine*):

```
.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking first_stage --hits 400 --label first_stage --block headline --out chapters/ch06/expected/test-first_stage.json > chapters/ch06/expected/test-first_stage.block.md
```
- `expected/test-first_stage.json`, `expected/test-first_stage.block.md` — the first phase alone, test.

Printed by `evaluate.py --block headline` (the same):

```
| measurement | value |
|---|---|
| ndcg@10 | **0.489** |
| recall@10 | 0.347 |
| recall@100 | 0.706 |
| mrr | 0.790 |
```

```
.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking ltr_text --hits 400 --label ltr_text --block headline --out chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/test-ltr_text.block.md
```
- `expected/test-ltr_text.json`, `expected/test-ltr_text.block.md` — the learned second phase, test.

```
| measurement | value |
|---|---|
| ndcg@10 | **0.491** |
| recall@10 | 0.344 |
| recall@100 | 0.709 |
| mrr | 0.789 |
```

```
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/test-first_stage.json chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/compare-test-vs-first-stage.block.md
```
- `expected/compare-test-vs-first-stage.block.md` — the test row against `first_stage`, per query.

Printed by `compare.py --block comparison` (the same):

```
ltr_text   ndcg@10 +0.001 [-0.006, +0.008], inside the noise   recall@100 +0.003 [-0.002, +0.009], inside the noise
```

```
.venv/bin/python shared/tools/compare.py --block evaluations chapters/ch06/expected/test-first_stage.json chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/compare-test-evaluations.block.md
```
- `expected/compare-test-evaluations.block.md` — the two test rows side by side.

Printed by `compare.py --block evaluations` (quality):

```
| run | ndcg@10 | recall@10 | recall@100 | mrr |
|---|---|---|---|---|
| first_stage | 0.489 | 0.347 | 0.706 | 0.790 |
| ltr_text | 0.491 | 0.344 | 0.709 | 0.789 |
```

(`expected/compare-test-vs-first-stage.block.md`, `expected/compare-test-evaluations.block.md`.) On test, 0.491 against 0.489, +0.001 [−0.006, +0.008]: inside the noise. On both splits the recall@100 difference is inside the noise too: a second phase reorders the first phase's top 400 and fetches nothing new, so recall@100 can move only by trading products between the top hundred and the three hundred below it, and here that trade does not show. <!-- C1 -->

**Rerank mode, the judged products only.** The same profiles, the same splits, with each query restricted to its judged products — the task the model was trained on. One measured pass each.

```
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking first_stage --hits 400 --mode rerank --passes 1 --label first_stage --block headline --out chapters/ch06/expected/validation-first_stage-rerank.json > chapters/ch06/expected/validation-first_stage-rerank.block.md
```
- `expected/validation-first_stage-rerank.json`, `expected/validation-first_stage-rerank.block.md` — the first phase alone, validation, rerank mode.

Printed by `evaluate.py --block headline` (the same):

```
| measurement | value |
|---|---|
| ndcg@10 | **0.732** |
| recall@10 | 0.598 |
| recall@100 | 1.000 |
| mrr | 0.957 |
```

```
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text --hits 400 --mode rerank --passes 1 --label ltr_text --block headline --out chapters/ch06/expected/validation-ltr_text-rerank.json > chapters/ch06/expected/validation-ltr_text-rerank.block.md
```
- `expected/validation-ltr_text-rerank.json`, `expected/validation-ltr_text-rerank.block.md` — the learned second phase, validation, rerank mode.

```
| measurement | value |
|---|---|
| ndcg@10 | **0.745** |
| recall@10 | 0.601 |
| recall@100 | 1.000 |
| mrr | 0.961 |
```

```
.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking first_stage --hits 400 --mode rerank --passes 1 --label first_stage --block headline --out chapters/ch06/expected/test-first_stage-rerank.json > chapters/ch06/expected/test-first_stage-rerank.block.md
```
- `expected/test-first_stage-rerank.json`, `expected/test-first_stage-rerank.block.md` — the first phase alone, test, rerank mode.

```
| measurement | value |
|---|---|
| ndcg@10 | **0.723** |
| recall@10 | 0.601 |
| recall@100 | 1.000 |
| mrr | 0.958 |
```

```
.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking ltr_text --hits 400 --mode rerank --passes 1 --label ltr_text --block headline --out chapters/ch06/expected/test-ltr_text-rerank.json > chapters/ch06/expected/test-ltr_text-rerank.block.md
```
- `expected/test-ltr_text-rerank.json`, `expected/test-ltr_text-rerank.block.md` — the learned second phase, test, rerank mode.

```
| measurement | value |
|---|---|
| ndcg@10 | **0.731** |
| recall@10 | 0.604 |
| recall@100 | 1.000 |
| mrr | 0.959 |
```

```
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/validation-first_stage-rerank.json chapters/ch06/expected/validation-ltr_text-rerank.json > chapters/ch06/expected/compare-validation-rerank-vs-first-stage.block.md
```
- `expected/compare-validation-rerank-vs-first-stage.block.md` — validation, rerank mode, against `first_stage`, per query.

Printed by `compare.py --block comparison` (the same):

```
ltr_text   ndcg@10 +0.013 [+0.006, +0.021], real   recall@100 +0.000 [+0.000, +0.000], inside the noise
```

```
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/test-first_stage-rerank.json chapters/ch06/expected/test-ltr_text-rerank.json > chapters/ch06/expected/compare-test-rerank-vs-first-stage.block.md
```
- `expected/compare-test-rerank-vs-first-stage.block.md` — test, rerank mode, against `first_stage`, per query.

```
ltr_text   ndcg@10 +0.008 [+0.002, +0.015], real   recall@100 +0.000 [+0.000, +0.000], inside the noise
```

(`expected/compare-{validation,test}-rerank-vs-first-stage.block.md`.) In rerank mode a query returns every product judged for it, so recall@100 is 1.000 by construction and its difference is zero; only the order is being measured. On the judged products the model is a real gain on both splits: validation 0.745 against 0.732, +0.013 [+0.006, +0.021]; test 0.731 against 0.723, +0.008 [+0.002, +0.015]. <!-- C2 --> So the model has learned something real about ordering products against a query; over the four hundred candidates a query retrieves, what it learned does not lift ndcg@10 clearly past the first phase's — that bracket still reaches below zero. <!-- C2 --> The rerank-mode numbers are higher than the retrieval-mode ones because the task is easier — the known products of each query to order instead of four hundred mostly unjudged ones — and the two are not compared with each other.

## What the model reads, and why the gain is small

*Most of what the model uses is the vector closeness and the title's completeness, signals the first phase already scores: a text-only model on this catalogue mostly re-learns its own baseline.* <!-- C4 -->

**Why look inside the model.** A gain inside the noise is either a method that did not work or a method with nothing new to work with. A GBDT records how much each feature helped: every time a tree splits on a feature, the improvement in its training objective is credited to that feature, and the sum over all trees is that feature's **gain**. A feature never split on has gain 0 — the model did not use it at all.

```
.venv/bin/python chapters/ch06/train_ltr.py --from chapters/ch06/expected/train-text.json --block importance > chapters/ch06/expected/train-text-importance.block.md
```
- `expected/train-text-importance.block.md` — the served model's gain per feature, printed from its report.

Printed by `train_ltr.py --block importance` (quality — the served 3 × 100 model; a reader's model trained from the same log prints the same table):

```
| feature | gain |
|---|---|
| `vector` | 4204.2 |
| `fieldMatch(title).completeness` | 1783.7 |
| `textSimilarity(title).score` | 256.4 |
| `lexical` | 227.3 |
| `fieldMatch(title)` | 176.1 |
| `brand_score` | 174.0 |
| `textSimilarity(title).fieldCoverage` | 109.2 |
| `nativeRank` | 87.3 |
| `elementCompleteness(bullets).completeness` | 85.1 |
| `bullets_score` | 83.9 |
| `nativeProximity` | 66.4 |
| `fieldMatch(title).fieldCompleteness` | 63.2 |
| `fieldMatch(title).head` | 62.4 |
| `fieldMatch(title).significance` | 58.6 |
| `fieldMatch(title).earliness` | 43.4 |
| `elementCompleteness(bullets).fieldCompleteness` | 18.0 |
| `fieldMatch(title).gapLength` | 16.4 |
| `nativeFieldMatch` | 7.8 |
| `title_score` | 7.3 |
| `fieldMatch(description).completeness` | 7.2 |
| `fieldMatch(title).occurrence` | 7.0 |
| `description_score` | 0.0 |
| `nativeAttributeMatch` | 0.0 |
| `fieldMatch(title).proximity` | 0.0 |
| `fieldMatch(title).unweightedProximity` | 0.0 |
| `fieldMatch(title).absoluteProximity` | 0.0 |
| `fieldMatch(title).queryCompleteness` | 0.0 |
| `fieldMatch(title).longestSequence` | 0.0 |
| `fieldMatch(title).longestSequenceRatio` | 0.0 |
| `fieldMatch(title).orderness` | 0.0 |
| `fieldMatch(title).outOfOrder` | 0.0 |
| `fieldMatch(title).gaps` | 0.0 |
| `fieldMatch(title).tail` | 0.0 |
| `fieldMatch(title).segments` | 0.0 |
| `fieldMatch(title).weightedOccurrence` | 0.0 |
| `fieldMatch(title).significantOccurrence` | 0.0 |
| `fieldMatch(title).importance` | 0.0 |
| `fieldMatch(title).relatedness` | 0.0 |
| `fieldMatch(title).matches` | 0.0 |
| `fieldMatch(description).proximity` | 0.0 |
| `fieldMatch(description).earliness` | 0.0 |
| `elementCompleteness(bullets).queryCompleteness` | 0.0 |
| `textSimilarity(title).proximity` | 0.0 |
| `textSimilarity(title).order` | 0.0 |
| `textSimilarity(title).queryCoverage` | 0.0 |
| `matches(title)` | 0.0 |
| `matches(bullets)` | 0.0 |
| `matches(description)` | 0.0 |
| `matches(brand)` | 0.0 |
| `queryTermCount` | 0.0 |
```

(`expected/train-text-importance.block.md`.) `vector` carries 4,204.2 of the model's 7,544.6 total gain, 56 %, and `fieldMatch(title).completeness` 1,783.7, 24 %; twenty-one of the fifty features are split on at all, and the other twenty-nine never. <!-- C4 -->

**Why that makes the gain small.** The first phase already scores every candidate with `lexical / (1 + lexical) + vector`: the vector closeness, and a lexical sum whose biggest bonus is the share of query words the title holds. The two features the model leans on hardest are that same closeness and the title's completeness, a close relative of that bonus. A model whose most useful inputs are the first phase's own inputs mostly re-learns the first phase — it can sharpen the order a little among the judged products, which is what rerank mode saw, but it has little the first phase did not already have to reorder four hundred candidates with. <!-- C4 -->

**Why it points to the data, not the method.** Where a learned second phase earns its place in an online shop, it is usually on signals no hand-written text formula carries: how often shoppers clicked a product for queries like this one, how often they bought it, its price against the others, its rating, its stock. ESCI's labels are human judgements of query–product pairs, and its catalogue carries no clicks, no sales, no price and no rating — so every feature this chapter can give the model is a text or vector feature, and those are the ones the first phase is already built from; no behavioural feature exists here to try. The method is the standard one, trained the standard way; on this catalogue, with these features, the first phase leaves it little to find. <!-- C4 -->

## The shape, chosen in the engine

*No shape rescues it: every shape tried reads inside the noise in the engine, the shape picked offline is not the one served, and the served shape is 3 × 100.* <!-- C3 -->

**Why the shape is tested again here.** The offline grid chose 3 × 300 by ranking judged pairs. The engine ranks four hundred retrieved candidates. A shape that fits the judged pairs a little more closely may order the unjudged candidates around them no better, or worse — the offline-is-not-the-engine warning from *Learning a second phase from the log*. So the shapes are deployed and measured as `ltr_text` was: retrieval mode, depth 400, validation only. Test is not read for them: test is read once, for the shape chosen here.

```
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_3x50 --hits 400 --label ltr_text_3x50 --block headline --out chapters/ch06/expected/validation-ltr_text_3x50.json > chapters/ch06/expected/validation-ltr_text_3x50.block.md
```
- `expected/validation-ltr_text_3x50.json`, `expected/validation-ltr_text_3x50.block.md` — fifty trees.

Printed by `evaluate.py --block headline` (the same):

```
| measurement | value |
|---|---|
| ndcg@10 | **0.488** |
| recall@10 | 0.332 |
| recall@100 | 0.690 |
| mrr | 0.784 |
```

```
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_3x200 --hits 400 --label ltr_text_3x200 --block headline --out chapters/ch06/expected/validation-ltr_text_3x200.json > chapters/ch06/expected/validation-ltr_text_3x200.block.md
```
- `expected/validation-ltr_text_3x200.json`, `expected/validation-ltr_text_3x200.block.md` — two hundred trees.

```
| measurement | value |
|---|---|
| ndcg@10 | **0.488** |
| recall@10 | 0.330 |
| recall@100 | 0.687 |
| mrr | 0.788 |
```

```
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_grid --hits 400 --label ltr_text_grid --block headline --out chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/validation-ltr_text_grid.block.md
```
- `expected/validation-ltr_text_grid.json`, `expected/validation-ltr_text_grid.block.md` — the grid's 3 × 300.

```
| measurement | value |
|---|---|
| ndcg@10 | **0.487** |
| recall@10 | 0.329 |
| recall@100 | 0.686 |
| mrr | 0.789 |
```

```
.venv/bin/python shared/tools/compare.py --block evaluations chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-evaluations.block.md
```
- `expected/compare-validation-evaluations.block.md` — all five validation rows side by side.

Printed by `compare.py --block evaluations` (the same):

```
| run | ndcg@10 | recall@10 | recall@100 | mrr |
|---|---|---|---|---|
| first_stage | 0.482 | 0.332 | 0.691 | 0.778 |
| ltr_text | 0.489 | 0.331 | 0.692 | 0.786 |
| ltr_text_3x50 | 0.488 | 0.332 | 0.690 | 0.784 |
| ltr_text_3x200 | 0.488 | 0.330 | 0.687 | 0.788 |
| ltr_text_grid | 0.487 | 0.329 | 0.686 | 0.789 |
```

(`expected/compare-validation-evaluations.block.md`; the brackets are the last three rows of `expected/compare-validation-vs-first-stage.block.md`, in the previous section.) In the engine, 3 × 50, 3 × 100, 3 × 200 and the grid's 3 × 300 read 0.487 to 0.489, and every one of them is inside the noise against the first phase, +0.006 to +0.008 — 3 × 100 and 3 × 50 at its edge. <!-- C3 --> Offline the grid preferred 3 × 300 to 3 × 100; in the engine it is the lowest of the four, and none of the four can be told apart from the first phase. <!-- C3 -->

**The rule, and the served shape.** The shape is chosen where it is used: in the engine, in retrieval mode, on validation. No shape here wins; among four the engine cannot tell apart, the chapter serves 3 × 100 — the highest of four readings that nothing separates: each sits inside the noise against the first phase, and no bracket between two shapes was computed — and reads test once, with it. <!-- C3 -->

## What the second phase costs

*The second phase's cost is small: on validation 30.8 ms at p50 against the first phase's 31.1 ms, inside the first phase's own pass-to-pass spread; on test about 3 ms higher than the first phase at p50 (33.5 against 30.6 ms); and the index this chapter's package holds settles at 932 MB.* <!-- C5 -->

**Why it costs anything.** The first phase is one short formula per candidate. The second phase evaluates a hundred trees on each of four hundred candidates per query, and computes the features those trees read, on the content node. That is work on every query; how much of it shows in the time a query takes is what the table below reads.

```
.venv/bin/python shared/tools/compare.py --block evaluations-latency chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-latency.block.md
```
- `expected/compare-validation-latency.block.md` — p50 / p95 for the five validation rows, read from the reports.

Printed by `compare.py --block evaluations-latency` (cost — Apple M4 Pro, a 4 CPU / 10 GB container VM (Rancher Desktop), median of 3 warm passes after a discarded warm-up pass, client-measured, 400 hits per query, validation split, on a container a second full feed of the catalogue had passed through since its fresh entrance — the feed and memory readings in this chapter are from that entrance, a day and a half earlier; your machine will differ):

```
| run | p50 | p95 |
|---|---|---|
| first_stage | 31.1 ms | 41.8 ms |
| ltr_text | 30.8 ms | 40.3 ms |
| ltr_text_3x50 | 29.5 ms | 38.2 ms |
| ltr_text_3x200 | 30.8 ms | 40.5 ms |
| ltr_text_grid | 31.7 ms | 42.4 ms |

Warm readings. The whole query set was run once and discarded before any pass
was measured, so they describe a container whose index has already been
touched. A cold container answers its first queries more slowly; this book does
not measure by how much, or for how long.
```

(`expected/compare-validation-latency.block.md`.) The learned second phase's cost is small. On validation the second row's 30.8 ms at p50 sits against the first row's 31.1 ms, inside the spread of the first phase's own three measured passes, 30.5 to 32.0 ms at p50 (`expected/validation-first_stage.json`, `per_pass_p50_ms`); the p95s, 40.3 against 41.8 ms, are read side by side. On test the second phase reads about 3 ms higher than the first phase at p50, 33.5 against 30.6 ms, and higher on each of the three passes: 33.4 to 34.0 ms against 29.7 to 30.8 ms at p50 (`expected/test-ltr_text.json`, `expected/test-first_stage.json`, `per_pass_p50_ms`). <!-- C5 --> The shape rows are one run each too (the median of three warm passes), with no bracket, and are not ranked against each other.

**Memory.** This chapter adds no field, so the index holds what chapter 5's did: the documents, their title vectors, and the structures that search them. The reading is taken once, on the fresh entrance, straight after the feed and before any query, so it describes the index as the feed left it:

```
.venv/bin/python shared/tools/memory.py --settle 600 --rounds 3 --tolerance 0.01 --out chapters/ch06/expected/memory.json > chapters/ch06/expected/memory.block.md
```
- `expected/memory.json`, `expected/memory.block.md` — the content node's allocated memory for the `product` documents, read until two readings ten minutes apart agree within 1 %, at most three rounds. Run it first, before anything else in the run sheet; on the continuation entrance the container has already answered chapter 5's queries, so a reading there describes a different state, and the one below is the fresh entrance's.

Printed by `memory.py` (cost — Apple M4 Pro, a 4 CPU / 10 GB container VM (Rancher Desktop), one settled reading; your machine will differ):

```
| what | memory | how |
|---|---|---|
| the vectors, by hand | 156 MB | 101,341 x 384 x 4 bytes |
| the index, measured | 932 MB | settled: two readings ten minutes apart agreed |
| everything else | 776 MB | 5.0x the vectors |
```

(`expected/memory.block.md`.) The index settles at 932 MB on a fresh container straight after its feed; the vectors alone, worked out by hand as 101,341 titles × 384 numbers × 4 bytes, are 156 MB of it. <!-- C5 --> The model files are not in this figure: they are read by the content node's ranking code, not stored per document. A reranker that stores something for every product at indexing time adds to the index; this reading, with no reranker anywhere, is the baseline such an addition would be read against.

## One query under both profiles

*On `running shoes` the model's score is the order, on a scale of its own beside the first phase's two signals, and two products that differ only by colour tie.* <!-- C8 -->

**Why look at one query.** Brackets say how the model does over seven hundred queries; they do not show what its score is. One query, ten hits, under each profile, shows the numbers the order is made from.

```
.venv/bin/python shared/tools/query.py --query "running shoes" --retriever hybrid --ranking ltr_text --hits 10 --block features > chapters/ch06/expected/features-running-shoes-ltr_text.block.md
```
- `expected/features-running-shoes-ltr_text.block.md`

```
.venv/bin/python shared/tools/query.py --query "running shoes" --retriever hybrid --ranking first_stage --hits 10 --block features > chapters/ch06/expected/features-running-shoes-first_stage.block.md
```
- `expected/features-running-shoes-first_stage.block.md`

Printed by `query.py --block features` (quality — a reader's run reproduces the order and the scores, within the thousandths the HNSW graph moves `vector` between containers):

```
_Query 'running shoes', rank profile `ltr_text`, deployed_embedders: embedder=BAAI/bge-small-en-v1.5@5c38ec7c_

| rank | relevance | title | lexical | ltr_score | vector | secondPhase |
|---|---|---|---|---|---|---|
| 1 | 1.396 | Mens Running Shoes Non Slip Athletic Walking Blade Type Sneakers White | 11.632 | 1.396 | 0.810 | 1.396 |
| 2 | 1.396 | Mens Running Shoes Non Slip Athletic Walking Blade Type Sneakers Black | 11.632 | 1.396 | 0.812 | 1.396 |
| 3 | 1.387 | Nike Women's Running Shoes, Black/White, 5 us | 12.251 | 1.387 | 0.805 | 1.387 |
| 4 | 1.252 | Nike Kid's Tanjun Running Shoe, Black/White-white, 6 Toddler | 11.990 | 1.252 | 0.795 | 1.252 |
| 5 | 1.252 | Nike Women's Competition Running Shoes, White/Black, 4.5 UK | 11.990 | 1.252 | 0.796 | 1.252 |
| 6 | 1.233 | Skechers mens Energy Afterburn road running shoes, Black,8 medium | 12.118 | 1.233 | 0.794 | 1.233 |
| 7 | 1.125 | Women's Running Shoes Lightweight Athletic Breathable Sport Air Cushio | 11.309 | 1.125 | 0.816 | 1.125 |
| 8 | 1.111 | Nike Kids' Preschool Flex Runner Running Shoes (Light Thistle/White-Li | 11.521 | 1.111 | 0.815 | 1.111 |
| 9 | 1.076 | Soulsfeng Running Shoes Men Sneakers Fashion Lightweight Breathable Me | 12.240 | 1.076 | 0.797 | 1.076 |
| 10 | 1.070 | Nike Women's Running Shoes, Black/Gunsmoke/Oil Grey/White, 7.5 Wide | 11.747 | 1.070 | 0.804 | 1.070 |
```

```
_Query 'running shoes', rank profile `first_stage`, deployed_embedders: embedder=BAAI/bge-small-en-v1.5@5c38ec7c_

| rank | relevance | title | firstPhase | lexical | vector |
|---|---|---|---|---|---|
| 1 | 1.742 | Haforever Men’s Running Shoes, Lightweight Casual Sneakers Workout Spo | 1.742 | 11.921 | 0.819 |
| 2 | 1.735 | Nike Kids' Preschool Flex Runner Running Shoes (Light Thistle/White-Li | 1.735 | 11.521 | 0.815 |
| 3 | 1.735 | Women's Running Shoes Lightweight Athletic Breathable Sport Air Cushio | 1.735 | 11.309 | 0.816 |
| 4 | 1.733 | Mens Running Shoes Non Slip Athletic Walking Blade Type Sneakers Black | 1.733 | 11.632 | 0.812 |
| 5 | 1.731 | Running Shoes for Men Fashion Tennis Shoes Men's Sneakers Slip on Ligh | 1.731 | 11.745 | 0.809 |
| 6 | 1.731 | Mens Running Shoes Non Slip Athletic Walking Blade Type Sneakers White | 1.731 | 11.632 | 0.810 |
| 7 | 1.729 | Nike Women's Running Shoes, Black/White, 5 us | 1.729 | 12.251 | 0.805 |
| 8 | 1.729 | Nike Men's Running Shoes, Green (Electric Green/Black/Vapor Green/Phan | 1.729 | 11.632 | 0.808 |
| 9 | 1.725 | Nike Women's Running Shoes, Black/Gunsmoke/Oil Grey/White, 7.5 Wide | 1.725 | 11.747 | 0.804 |
| 10 | 1.723 | Nike Girl's Revolution 4 (TDV) Running Shoes (9 Toddler M, Tea Berry/B | 1.723 | 11.309 | 0.804 |
```

(`expected/features-running-shoes-ltr_text.block.md`, `expected/features-running-shoes-first_stage.block.md`.) Under `ltr_text`, `relevance` — the score the order is sorted by — is `ltr_score`, the model's output, and is `secondPhase`, the value the global-phase expression passes through: the second phase's score is the order. Beside it sit three scales that have nothing to do with each other: the model's score, 1.07 to 1.40 here; `lexical`, 11.3 to 12.3; and `vector`, 0.79 to 0.82. <!-- C8 --> The model's number is not a probability or a grade; it means only "higher goes first".

**Ties.** The first two rows are the same shoe in white and in black, and the model gives both exactly 1.396. <!-- C8 --> That is what a model of small trees does: each tree reads a feature only as which side of a threshold it falls on, so two candidates whose features fall on the same side of every threshold in all hundred trees get the same sum, to the last digit. Here the titles differ by one word the query does not contain, `lexical` is the same, 11.632, and `vector` differs by 0.002; whatever else differs between the two, it falls on the same side of every threshold the hundred trees use. The first phase, which uses `vector` as a continuous number, does tell them apart: under `first_stage` the same two products are 1.733 and 1.731, rows 4 and 6. <!-- C8 --> Which of two tied products comes first under `ltr_text` is decided by the engine's own fallback order, not by the model; a shopper sees the two side by side either way.

## What it cannot do

**It does not beat the first phase where a shopper would see it.** In retrieval mode — the request a shopper's search sends — the learned second phase reads inside the noise against the first phase on both splits, on validation only just: +0.008 [−0.001, +0.016] on validation, +0.001 [−0.006, +0.008] on test. <!-- C1 --> No shape tried changes that (+0.006 to +0.008, all inside the noise). <!-- C3 -->

**It cannot widen what the first phase found.** A second phase reorders what the first phase retrieved and adds no candidate of its own; the hundred it keeps hold as many relevant products as the first phase's hundred did: recall@100 inside the noise on both splits. <!-- C1 -->

**It does not say how deeper trees do in the engine.** Only three-leaf shapes were deployed. The engine was not asked about trees of 7, 15 or 31 leaves; offline the grid's best shape has three leaves, and the best 7-, 15- and 31-leaf shapes all score below it (`expected/train-text-grid.block.md`); offline is not the engine, so how they would order the retrieved candidates is not measured here. <!-- C3 -->

**Fifty text features cannot carry what the corpus does not hold.** The model's gain sits mostly on `vector` (56 %) and `fieldMatch(title).completeness` (24 %), the first phase's own kind of evidence, and twenty-nine of the fifty features are never used. <!-- C4 --> ESCI carries no behavioural or commercial signal for a model to add, so on this catalogue the method has little new to work with.

**One machine.** Every cost figure here — the second phase's small cost at p50 and the 932 MB index — is one reading on one machine, Apple M4 Pro, a 4 CPU / 10 GB container VM (Rancher Desktop), on one content node. <!-- C5 --> With several content nodes, each would rescore its own top 400; this chapter does not measure that.

## Take-aways

The engine can compute fifty text features for every judged pair, and a log of them, with ESCI's labels, is what a ranking model is learned from. <!-- C6 --> A small GBDT trained with lambdarank on that log is a real gain on the judged products, on both splits <!-- C2 --> — and over the four hundred candidates a query actually retrieves, it reads inside the noise on both, on validation only just, with recall@100 unchanged. <!-- C1 --> Its gain sits mostly on the vector closeness and the title's completeness, the first phase's own evidence: on a catalogue with no clicks, sales, price or rating, a text-only model mostly re-learns its baseline. <!-- C4 --> The shape is chosen in the engine, not offline, and no shape changes the verdict; the served one is 3 × 100, and its cost at p50 is small, within a few milliseconds. <!-- C3 --> <!-- C5 --> The next chapter adds neural rerankers and retrains this model on their scores.

## Notes

### Run sheet

These commands, run in this order, produced every report and block this chapter cites: the memory reading on the fresh entrance's container straight after its feed, and the rest on the same container a day and a half later, after a second full feed of the catalogue had passed through it. `chapters/ch06/COMMANDS.md` carries the same commands verbatim and in this order, after the bootstrap line in the form that ran (the file's header says how it differs from `--fresh`), each with the files it wrote. Each line's comment names the section that explains it and what it writes. The seven retrieval-mode evaluations are the long ones — four passes over the query set each — and the grid is the longest of the training commands; everything else finishes in seconds or reads only files.

Every report carries `build`, `deployed_embedders` and a `host` stamp; the evaluation reports also carry `latency_conditions`, and `memory.json` carries `settled`. The training reports also carry the seed and the checksum of the feature log they were trained from.

```
# [What the second phase costs] → writes expected/memory.json, expected/memory.block.md
.venv/bin/python shared/tools/memory.py --settle 600 --rounds 3 --tolerance 0.01 --out chapters/ch06/expected/memory.json > chapters/ch06/expected/memory.block.md
# [What the engine can compute for a candidate, and the log that records it] → writes expected/features-train.json
.venv/bin/python chapters/ch06/features_log.py --split train --out chapters/ch06/expected/features-train.json
# [What the engine can compute for a candidate, and the log that records it] → writes expected/features-validation.json
.venv/bin/python chapters/ch06/features_log.py --split validation --out chapters/ch06/expected/features-validation.json
# [What the engine can compute for a candidate, and the log that records it] → writes expected/features-test.json
.venv/bin/python chapters/ch06/features_log.py --split test --out chapters/ch06/expected/features-test.json
# [What the engine can compute for a candidate, and the log that records it] → writes expected/features-log.block.md
.venv/bin/python chapters/ch06/features_log.py --from chapters/ch06/expected/features-train.json chapters/ch06/expected/features-validation.json chapters/ch06/expected/features-test.json --block features-log > chapters/ch06/expected/features-log.block.md
# [Learning a second phase from the log] → writes expected/train-text.json, app/models/ltr_text.json
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 100 --out chapters/ch06/expected/train-text.json --model-out chapters/ch06/app/models/ltr_text.json
# [Learning a second phase from the log] → writes expected/train-text-3x50.json, app/models/ltr_text_3x50.json
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 50 --out chapters/ch06/expected/train-text-3x50.json --model-out chapters/ch06/app/models/ltr_text_3x50.json
# [Learning a second phase from the log] → writes expected/train-text-3x200.json, app/models/ltr_text_3x200.json
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 200 --out chapters/ch06/expected/train-text-3x200.json --model-out chapters/ch06/app/models/ltr_text_3x200.json
# [Learning a second phase from the log] → writes expected/train-text-grid.json, app/models/ltr_text_grid.json (long: sixteen models)
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --grid --out chapters/ch06/expected/train-text-grid.json --model-out chapters/ch06/app/models/ltr_text_grid.json
# [Learning a second phase from the log] → writes expected/train-text-grid.block.md
.venv/bin/python chapters/ch06/train_ltr.py --from chapters/ch06/expected/train-text-grid.json --block grid > chapters/ch06/expected/train-text-grid.block.md
# [What the model reads, and why the gain is small] → writes expected/train-text-importance.block.md
.venv/bin/python chapters/ch06/train_ltr.py --from chapters/ch06/expected/train-text.json --block importance > chapters/ch06/expected/train-text-importance.block.md
# [Learning a second phase from the log] → writes nothing under expected/ (deploys the trained model files)
vespa deploy --wait 300 chapters/ch06/app
# [The learned second phase against the first phase alone] → writes expected/validation-first_stage.json, expected/validation-first_stage.block.md (long)
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking first_stage --hits 400 --label first_stage --block headline --out chapters/ch06/expected/validation-first_stage.json > chapters/ch06/expected/validation-first_stage.block.md
# [The learned second phase against the first phase alone] → writes expected/validation-ltr_text.json, expected/validation-ltr_text.block.md (long)
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text --hits 400 --label ltr_text --block headline --out chapters/ch06/expected/validation-ltr_text.json > chapters/ch06/expected/validation-ltr_text.block.md
# [The shape, chosen in the engine] → writes expected/validation-ltr_text_3x50.json, expected/validation-ltr_text_3x50.block.md (long)
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_3x50 --hits 400 --label ltr_text_3x50 --block headline --out chapters/ch06/expected/validation-ltr_text_3x50.json > chapters/ch06/expected/validation-ltr_text_3x50.block.md
# [The shape, chosen in the engine] → writes expected/validation-ltr_text_3x200.json, expected/validation-ltr_text_3x200.block.md (long)
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_3x200 --hits 400 --label ltr_text_3x200 --block headline --out chapters/ch06/expected/validation-ltr_text_3x200.json > chapters/ch06/expected/validation-ltr_text_3x200.block.md
# [The shape, chosen in the engine] → writes expected/validation-ltr_text_grid.json, expected/validation-ltr_text_grid.block.md (long)
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_grid --hits 400 --label ltr_text_grid --block headline --out chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/validation-ltr_text_grid.block.md
# [The learned second phase against the first phase alone] → writes expected/test-first_stage.json, expected/test-first_stage.block.md (long)
.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking first_stage --hits 400 --label first_stage --block headline --out chapters/ch06/expected/test-first_stage.json > chapters/ch06/expected/test-first_stage.block.md
# [The learned second phase against the first phase alone] → writes expected/test-ltr_text.json, expected/test-ltr_text.block.md (long)
.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking ltr_text --hits 400 --label ltr_text --block headline --out chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/test-ltr_text.block.md
# [The learned second phase against the first phase alone] → writes expected/validation-first_stage-rerank.json, expected/validation-first_stage-rerank.block.md
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking first_stage --hits 400 --mode rerank --passes 1 --label first_stage --block headline --out chapters/ch06/expected/validation-first_stage-rerank.json > chapters/ch06/expected/validation-first_stage-rerank.block.md
# [The learned second phase against the first phase alone] → writes expected/validation-ltr_text-rerank.json, expected/validation-ltr_text-rerank.block.md
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text --hits 400 --mode rerank --passes 1 --label ltr_text --block headline --out chapters/ch06/expected/validation-ltr_text-rerank.json > chapters/ch06/expected/validation-ltr_text-rerank.block.md
# [The learned second phase against the first phase alone] → writes expected/test-first_stage-rerank.json, expected/test-first_stage-rerank.block.md
.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking first_stage --hits 400 --mode rerank --passes 1 --label first_stage --block headline --out chapters/ch06/expected/test-first_stage-rerank.json > chapters/ch06/expected/test-first_stage-rerank.block.md
# [The learned second phase against the first phase alone] → writes expected/test-ltr_text-rerank.json, expected/test-ltr_text-rerank.block.md
.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking ltr_text --hits 400 --mode rerank --passes 1 --label ltr_text --block headline --out chapters/ch06/expected/test-ltr_text-rerank.json > chapters/ch06/expected/test-ltr_text-rerank.block.md
# [The learned second phase against the first phase alone] → writes expected/compare-validation-vs-first-stage.block.md
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-vs-first-stage.block.md
# [The learned second phase against the first phase alone] → writes expected/compare-test-vs-first-stage.block.md
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/test-first_stage.json chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/compare-test-vs-first-stage.block.md
# [The learned second phase against the first phase alone] → writes expected/compare-validation-rerank-vs-first-stage.block.md
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/validation-first_stage-rerank.json chapters/ch06/expected/validation-ltr_text-rerank.json > chapters/ch06/expected/compare-validation-rerank-vs-first-stage.block.md
# [The learned second phase against the first phase alone] → writes expected/compare-test-rerank-vs-first-stage.block.md
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/test-first_stage-rerank.json chapters/ch06/expected/test-ltr_text-rerank.json > chapters/ch06/expected/compare-test-rerank-vs-first-stage.block.md
# [The shape, chosen in the engine] → writes expected/compare-validation-evaluations.block.md
.venv/bin/python shared/tools/compare.py --block evaluations chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-evaluations.block.md
# [The learned second phase against the first phase alone] → writes expected/compare-test-evaluations.block.md
.venv/bin/python shared/tools/compare.py --block evaluations chapters/ch06/expected/test-first_stage.json chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/compare-test-evaluations.block.md
# [What the second phase costs] → writes expected/compare-validation-latency.block.md
.venv/bin/python shared/tools/compare.py --block evaluations-latency chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-latency.block.md
# [One query under both profiles] → writes expected/features-running-shoes-ltr_text.block.md
.venv/bin/python shared/tools/query.py --query "running shoes" --retriever hybrid --ranking ltr_text --hits 10 --block features > chapters/ch06/expected/features-running-shoes-ltr_text.block.md
# [One query under both profiles] → writes expected/features-running-shoes-first_stage.block.md
.venv/bin/python shared/tools/query.py --query "running shoes" --retriever hybrid --ranking first_stage --hits 10 --block features > chapters/ch06/expected/features-running-shoes-first_stage.block.md
```

### What goes wrong, and how you would know

- **The `ml` group is missing.** `train_ltr.py` imports LightGBM as it starts; in a venv without the group it stops there with Python's `ModuleNotFoundError: No module named 'lightgbm'`, before anything is read or trained. `./bootstrap.sh ch06` installs the group; a venv you built some other way, or a `.venv` copied from chapter 5, does not have it.
- **A profile that declares an input the request does not set.** An input a rank profile declares and a request leaves unset is filled with zeros by the engine, silently, and every feature that reads it would be logged as a number that is not one. `features_log.py` reads the profile's `inputs { }` block and checks every logging request against it; pointed with `--profile` at a profile whose declared input its request does not set, it stops before querying with `the logging request does not set input.query(<name>), which the profile declares; the engine would zero-fill them silently and every feature that reads them would be logged wrong`. The `features` profile here declares nothing beyond chapter 5's inputs, which the union request sets.
- **Training without the fixed seed, or on a different log.** The training commands pass no `--seed`, so they use 42; another seed, or a log taken on another container whose `vector` column moved in the thousandths, can write a model file with a different checksum than `expected/train-text*.json` records, and the engine rows can move. Nothing errors: compare the checksum in the report your run wrote with the committed one.
- **A log taken without the four pinned averages, or on another catalogue or build.** Logged through a profile that does not set the four `bm25(<field>).averageFieldLength` values, or on a catalogue or build other than this one, the five BM25-based columns are computed from other field-length averages, and the model trained on that log reads statistics it was not trained on. Nothing errors: compare the CSV checksum in the log report your run wrote with the committed one.
- **A later chapter's log in this chapter's place.** A later chapter's log written to the same path, `builds/<build>/features/`, replaces this one. To retrain here after such a run, log again with this chapter's three `features_log.py` commands; otherwise `train_ltr.py` trains on whatever columns it finds — a different list from the fifty in `expected/train-text.json`. Training does not refuse it: compare the `columns` list in the training report your run wrote with the committed one.
- **A model file under the wrong name or path.** `lightgbm("ltr_text.json")` reads `app/models/ltr_text.json` from the package. A file written elsewhere — `--model-out` pointing outside `app/models/`, or a different file name — is not in what `vespa deploy` uploads, and the profile names a model file the package does not contain; the deploy does not succeed with it. Retraining also overwrites the shipped files in place, so a retrained model is only served after the `vespa deploy` that follows the training commands.

---

> **Who this section is for.** Everything above the line is for the person
> running this chapter — addressed as "you": the commands, the
> rank profiles and model files, the results the chapter reports. Everything below it is
> for whoever writes the chapter text — how our questions map to the outline,
> what the code supports and what it does not, and what to be careful about. The
> book's own reader is spoken *about* below the line, in the third person.
> Above it, "you" — and "a reader", where a sentence says one — is whoever
> runs this chapter, who may or may not be that reader.
> (A reader-half sentence may point below the line as further reading; it may
> not depend on it — the reader half reads complete on its own.)
>
> **On the numbers below.** A difference is always written with a bracket
> after it — `+0.04 [+0.01, +0.08]` — and the bracket is the important half.
> It says where the true difference plausibly sits, given how few queries
> were used to measure it. When the bracket stays on one side of zero the
> difference is called **real**; when it spans zero the sample cannot tell
> the two things apart and it is called **inside the noise**. That is not
> hedging. It is the difference between a finding and a coincidence, and
> quoting the number without the bracket turns one into the other. The
> first chapter that reports a bracket explains, above its own divider, how
> it is worked out; nothing here needs more than knowing what it is for.

## For the chapter text

| our header | # | outline heading | what supports it here | honest state |
|---|---|---|---|---|
| *The scenario*; *What the second phase costs* | 1 | The precision-latency trade-off and why one ranking function is rarely enough | chapter 5's hand-written first phase and chapter 3's three hand-turned knobs set the scene; the fifty-feature log is what one hand-written function leaves unused; the latency and memory readings are the cost side | partial — neither side of the trade-off moves much here: the second phase's cost is small, and its gain over a shopper's retrieved candidates is inside the noise on both splits, on validation only just (*The honest result*, below); the chapter argues why one ranking function is rarely enough from what the engine can compute and a person cannot weigh, not from a measured trade-off |
| *The learned second phase against the first phase alone* | 2 | First-phase scoring across all matches | `first_stage`: chapter 5's `lexical / (1 + lexical) + vector` given a name and its global phase turned off, measured alone on both splits | supported |
| *Learning a second phase from the log*; *The learned second phase against the first phase alone* | 3 | Second-phase reranking on each content node | `ltr_text`'s `second-phase { rerank-count: 400 }` over a LightGBM model; one content node | supported — the feature-rich second phase of the outline's project detail, here a learned tree model over text features; one content node, so "on each" is described, not measured |
| — | 4 | Global-phase reranking after distributed result merging | — | not attempted here — moved to chapter 7; this chapter turns the global phase off in both profiles it compares |
| *What the engine can compute for a candidate, and the log that records it*; *What the model reads, and why the gain is small* | 5 | Tensor expressions, rank features, feature normalization, and feature logging | the `features` profile's fifty `match-features`; `features_log.py` and its log over all three splits; the importance table | supported for rank features and feature logging; feature normalization appears only as chapter 5's `lexical / (1 + lexical)`, which the first phase inherits — the tree model needs none of its own; no tensor expression is written in this chapter |
| — | 6 | Cross-encoders and late-interaction models as selective rerankers | — | not attempted here — moved to chapter 7 |
| — | 7 | Choosing rerank counts with NDCG and p95/p99 latency | — | not attempted here — moved to chapter 7; this chapter fixes the second phase's count at 400, the depth it measures at, and does not sweep it |
| *One query under both profiles* | 8 | [Figure: the ranking funnel from millions of matches to the final results] | the worked query's two blocks show what each phase's score looks like on ten hits; the counts a figure would draw (the union, the first phase's top 400, the ten shown) are in the profiles and the request | partial — not ours to draw; the material for a two-stage figure is here |
| *Learning a second phase from the log*; *The shape, chosen in the engine* | 7 › 2 | (outline chapter 7) Training a compact learning-to-rank model from exported features | `train_ltr.py` (LightGBM, lambdarank, seed 42), the sixteen-shape offline grid, the four served shapes, the engine's verdict on each | supported — moved here from chapter 7; the model is served in LightGBM's own format, not exported to ONNX, which the outline keeps in chapter 7 |

**The honest result, and why.** The chapter's result is that the standard method does not win here, and the chapter says why rather than dressing it up: the learned second phase is a real gain when it orders the judged products alone, and inside the noise against the first phase over what a shopper's search actually retrieves, on both splits, on validation only just; the model's gain sits mostly on `vector` and the title's completeness, which the first phase already scores; and ESCI carries no click, sales, price or rating signal, which is where a learned second phase usually earns its place in an online shop. The authors may tell it as a lesson about features rather than models: the method is sound, and on this catalogue it is handed nothing the first phase does not already use.

**Training size.** Trained on every query in ESCI's own training set rather than this chapter's sample, the validation gain became real and the test gain stayed inside the noise — a situation the authors may tell if they want to say that more data helps a little and does not change the conclusion. It is not one of the chapter's measurements and carries no figure.

**What the `features` profile logs, and what comes next.** The log is fifty text features — four per-field BM25 scores, the `native*` family, `fieldMatch` on title and description, bullet completeness, `textSimilarity` on the title, match flags, and the first phase's own `lexical` and `vector`. In the authors' order, chapter 7 adds neural rerankers and retrains this model on their scores; the natural way to tell it is that their scores become new columns in this same log, and that this chapter's result is why they are needed.

**One node.** Everything runs on one content node. Vespa runs a second phase on each content node over that node's own best candidates; the chapter describes this and does not measure it with more than one node.

**The dataset.** Like every chapter, this one runs on Amazon ESCI (101,341 products, the US hard-query sample), not the outline's `wiki_dpr`; the labels are ESCI's four human grades, which is also why there is no behavioural signal to learn from.

## Reading these measurements

**Inside the noise is not small.** +0.008 [−0.001, +0.016] on validation does not say the model adds 0.008; it says 735 queries cannot tell the model's order from the first phase's, and the true difference could be anywhere from a hair below zero to twice the printed one. Quoting "+0.008" without the bracket turns a non-result into a result.

**Rerank mode and retrieval mode are different tasks, and their numbers are not compared.** Rerank mode orders the judged products of each query (ndcg@10 0.723 to 0.745); retrieval mode orders four hundred retrieved candidates, most of them never judged, which count as irrelevant (0.482 to 0.491). The higher numbers are an easier task, not a better system. What carries over is the direction: the model's gain is real on the easier task and inside the noise on the real one.

**Offline scores are a third thing again.** The grid's 0.7467 is LightGBM's own ndcg@10 over the validation log's judged pairs; it is close to rerank mode in kind but computed outside the engine, and the chapter uses it only to see that deeper and longer models fall.

**Latency is warm, client-measured, and taken at 400 hits.** The 31.1 and 30.8 ms p50 on validation are for a request that returns 400 hits. The difference between the two profiles would be the second phase's cost: on validation it is smaller than the spread of the first phase's own three passes, 30.5 to 32.0 ms, and on test the second phase reads about 3 ms higher than the first phase at p50 (33.5 against 30.6 ms), and higher on each of the three passes — small either way. The absolute values belong to this request and are not comparable with chapter 5's latencies, taken at 100 hits. A cold container is slower on its first queries; the book does not measure by how much.

**One machine, one reading.** The latency and memory figures are one reading each on Apple M4 Pro, a 4 CPU / 10 GB container VM (Rancher Desktop); the four learned rows' p50s, 29.5 to 31.7 ms, are four readings this resolution cannot tell apart — fifty trees or three hundred — not a ranking.

**Where and when the readings were taken.** The quality and latency rows were taken on the chapter's container after a second full feed of the catalogue had passed through it; the feed and memory readings are from its fresh entrance a day and a half earlier, before the four averages were pinned — a rank-property changes how BM25 is computed, not what the index stores, so the 932 MB stands for the pinned package. The latency table is read as one run on one container, which is what a cost row is. The 932 MB is a single-feed reading: chapter 4's 1,194 MB is the same index read on a container fed twice (its transaction log 1.51 GB on disk against 0.38 GB here, `chapters/ch04/expected/memory.json`, `expected/memory.json`), 262 MB higher, so the two are not one measurement, and a later reading meant to be set against this one should be a single-feed reading too.

**The vector column moves in the thousandths.** Which neighbours the HNSW graph finds depends on the graph each feed builds, so `vector`, and every quality number that depends on it, can differ by a few thousandths between two containers fed the same catalogue. The checksums in the feature-log block are of one container's log; a reader's may differ in that column, and their model file with it. The BM25-based columns do not: the four average field lengths they read are pinned (*What the engine can compute for a candidate, and the log that records it*).

## What the chapter must disclose

**The outline describes a three-stage pipeline; this chapter is its first two stages, with a learned second phase.** The outline's project detail is a cheap first phase, a feature-rich second phase and an expensive global reranker, with candidate counts tuned against latency. This chapter is the first phase and a learned second phase over text features, compared with each other; the global reranker, the neural rerankers and the rerank-count tuning (outline headings 4, 6 and 7) are in chapter 7, and the outline's chapter 7 heading on training a learning-to-rank model is here — the authors asked for the standard method, a learned second phase over the engine's own features, to come first and on its own, before any neural reranker. The outline's quality/latency budget is here for two phases: ndcg@10 with brackets, and client p50 / p95, for the first phase alone and with the learned second phase; there is no p99, and the rerank count is fixed at 400, not tuned (heading 7, chapter 7). Of the outline's heading 5, the chapter shows rank features and feature logging; it writes no tensor expression, and the only normalization in it is chapter 5's squash of the BM25 sum.

**The result is inside the noise, and the chapter says so.** The outline's framing implies a learned stage pays its way; on this catalogue, over a shopper's retrieved candidates, it does not measurably, and the chapter's explanation — the model re-learns the first phase's own evidence, and the corpus has no behavioural signal — is the point, not a caveat.

**The model is served in LightGBM's own format.** The outline's chapter 7 speaks of exporting to ONNX; this chapter serves the trees directly with Vespa's `lightgbm(...)` ranking function, which reads LightGBM's JSON dump, and leaves ONNX to the chapter the outline puts it in.

**The chapter pins BM25's average field lengths.** On a catalogue past 100,000 documents the engine's per-field average length is a moving average that follows the order the documents were written in, so two feeds can give logs that differ in the five BM25-based columns, and a tree model trained on them can differ too. The chapter sets the four averages, to the values `features.profile` carries, in `features` and `first_stage` (`ltr_text` and its shapes inherit them), so those columns are the same on every feed; `vector` can still move. It is a fact about the engine's statistics, not a ranking choice; the authors may tell it as the production lesson the reader half draws — a model trained on logged scores has to see the same statistics when it serves — or leave it as a footnote.

**The shape served is not the one the offline grid picked.** The grid picked 3 × 300; the engine could not tell any of four shapes from the first phase, and the chapter serves 3 × 100, the highest of four readings that nothing separates: each sits inside the noise against the first phase, and no bracket between two shapes was computed. The chapter's rule is that a shape is chosen in the engine, in retrieval mode, on validation.

**Ties.** A model of three-leaf trees gives identical scores to candidates that fall on the same side of every threshold; the worked query shows two colours of one shoe at 1.396. The order between tied products is the engine's, not the model's.

**The corpus, the tools and the file names differ from the outline, as they have since chapter 2.** ESCI at 101,341 products, not `wiki_dpr`; the outline's `extract_rank_features.py`, `eval_ranker.py`, `latency_budget.py` and `trace_ranking.py` are replaced by `features_log.py`, `train_ltr.py` and the shared `evaluate.py`, `compare.py` and `query.py`.

**Conditions on every number.** Quality figures (ndcg, recall, mrr, the feature-log counts, the offline grid, the importance table, the worked query) are the ones a reader's own run reproduces, within the few thousandths the HNSW graph moves between containers. Cost figures — the feed (8m 33s at 197 docs/s on the fresh entrance), the latency table and the 932 MB memory reading — are one reading each on Apple M4 Pro, a 4 CPU / 10 GB container VM (Rancher Desktop), on one content node; a reader's own will differ. Test was read once, for `first_stage` and the served `ltr_text`; every choice was made on validation.
