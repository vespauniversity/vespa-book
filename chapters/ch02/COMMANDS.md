# ch02 COMMANDS

One line per command exactly as run, one line per file it wrote.

```
./bootstrap.sh ch02 --fresh
```
wrote nothing under `expected/`; its output is kept as `chapters/ch02/review/bootstrap-fresh.txt` (venv and container recreated, the existing build verified, `chapters/ch02/app` deployed — session ID 2 — 2,000 documents fed, ten checks)

```
./bootstrap.sh ch02
```
wrote nothing (every stage but the deploy skipped; this run deployed `chapters/ch02/app` — session ID 3 — and confirmed 2000 documents already in the index); its output is kept as `chapters/ch02/review/bootstrap-continue.txt`

```
time ./bootstrap.sh ch02 --fresh   # with shared/cache/ and builds/esci-us-hard-book-s42-kdd-v4/ both moved aside first; then compare sha256, restore both
```
wrote nothing under `expected/`; its output is kept as `chapters/ch02/review/bootstrap-cold.txt` (the corpus streamed from Hugging Face and rebuilt, then the container, deploy, feed and check stages as in the first `--fresh` run — the container itself was removed and recreated)

```
.venv/bin/python chapters/ch02/smoke_test.py --build builds/esci-us-hard-book-s42-kdd-v4 --limit 2000 --capture chapters/ch02/expected/smoke.json
```
wrote `chapters/ch02/expected/smoke.json`

```
.venv/bin/python shared/tools/feed.py builds/esci-us-hard-book-s42-kdd-v4/products.jsonl --limit 2000 --out chapters/ch02/expected/feed.json --label "ch02 2,000-document feed" > chapters/ch02/expected/feed.block.md
```
wrote `chapters/ch02/expected/feed.json`, `chapters/ch02/expected/feed.block.md`

```
.venv/bin/python chapters/ch02/smoke_test.py --block checks > chapters/ch02/expected/checks.block.md
```
wrote `chapters/ch02/expected/checks.block.md`

```
.venv/bin/python chapters/ch02/smoke_test.py --build builds/esci-us-hard-book-s42-kdd-v4 --limit 2000 --block smoke-output > chapters/ch02/expected/smoke-output.block.md
```
wrote `chapters/ch02/expected/smoke-output.block.md`

## Two measurements added after the first run (2026-09-15)

One makes the 2,000-document result a captured block rather than a remembered one; the other times the bootstrap path that rebuilds the corpus from the cached parquet files with no build present.

```
.venv/bin/python shared/tools/query.py --query "running shoes" --hits 5 --block query > chapters/ch02/expected/query-2000.block.md
```
wrote `chapters/ch02/expected/query-2000.block.md` (index at 2,000 documents, rank profile `default`)

```
mv builds/esci-us-hard-book-s42-kdd-v4 builds/keep-esci-us-hard-book-s42-kdd-v4 && time ./bootstrap.sh ch02   # then compare sha256, restore the kept build
```
wrote `chapters/ch02/review/bootstrap-cache-only.txt`
