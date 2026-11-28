# ch06 COMMANDS

One command per line, verbatim, followed by the file it wrote. Each file below
is written by exactly one command. Run in the order written, on one container,
the memory reading first. The bootstrap and the memory reading ran on that
container's fresh entrance; every later command ran on it a day and a half
later, after a second full feed of the catalogue had passed through it (the
README's *Reading these measurements* says what that changes). The bootstrap
line is the form that ran: `CONTAINER=` names the container the runs used (one
that did not exist yet) and `PATH=` puts the venv, already built, first on the path; the README's
reader runs `./bootstrap.sh ch06 --fresh` instead, which reaches the same
container state and builds the venv too.

## Core

# Bring the container up from a fresh start: create it, deploy the package,
# feed the catalogue once (writes `expected/feed.json`), print the state block.
# The runs behind the reports used this form; a reader starts with
# `./bootstrap.sh ch06 --fresh` (the header says how the two differ).
PATH="$PWD/.venv/bin:$PATH" CONTAINER=vespa-book-ch06k ./bootstrap.sh ch06
chapters/ch06/expected/feed.json

# Memory, straight after the feed and before any query: the content node's
# settled allocated memory for the `product` documents.
.venv/bin/python shared/tools/memory.py --settle 600 --rounds 3 --tolerance 0.01 --out chapters/ch06/expected/memory.json > chapters/ch06/expected/memory.block.md
chapters/ch06/expected/memory.json
chapters/ch06/expected/memory.block.md

# The feature log, one command per split: fifty text features for every judged
# pair, to `builds/<build>/features/features-<split>.csv` (gitignored) and a
# report under `expected/`.
.venv/bin/python chapters/ch06/features_log.py --split train --out chapters/ch06/expected/features-train.json
chapters/ch06/expected/features-train.json

.venv/bin/python chapters/ch06/features_log.py --split validation --out chapters/ch06/expected/features-validation.json
chapters/ch06/expected/features-validation.json

.venv/bin/python chapters/ch06/features_log.py --split test --out chapters/ch06/expected/features-test.json
chapters/ch06/expected/features-test.json

.venv/bin/python chapters/ch06/features_log.py --from chapters/ch06/expected/features-train.json chapters/ch06/expected/features-validation.json chapters/ch06/expected/features-test.json --block features-log > chapters/ch06/expected/features-log.block.md
chapters/ch06/expected/features-log.block.md

# Training: the second phase, text features only, seed 42. Three fixed shapes
# and the sixteen-point grid, each writing the served model file.
.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 100 --out chapters/ch06/expected/train-text.json --model-out chapters/ch06/app/models/ltr_text.json
chapters/ch06/expected/train-text.json
chapters/ch06/app/models/ltr_text.json

.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 50 --out chapters/ch06/expected/train-text-3x50.json --model-out chapters/ch06/app/models/ltr_text_3x50.json
chapters/ch06/expected/train-text-3x50.json
chapters/ch06/app/models/ltr_text_3x50.json

.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --leaves 3 --rounds 200 --out chapters/ch06/expected/train-text-3x200.json --model-out chapters/ch06/app/models/ltr_text_3x200.json
chapters/ch06/expected/train-text-3x200.json
chapters/ch06/app/models/ltr_text_3x200.json

.venv/bin/python chapters/ch06/train_ltr.py --split train --model second --grid --out chapters/ch06/expected/train-text-grid.json --model-out chapters/ch06/app/models/ltr_text_grid.json
chapters/ch06/expected/train-text-grid.json
chapters/ch06/app/models/ltr_text_grid.json

.venv/bin/python chapters/ch06/train_ltr.py --from chapters/ch06/expected/train-text-grid.json --block grid > chapters/ch06/expected/train-text-grid.block.md
chapters/ch06/expected/train-text-grid.block.md

.venv/bin/python chapters/ch06/train_ltr.py --from chapters/ch06/expected/train-text.json --block importance > chapters/ch06/expected/train-text-importance.block.md
chapters/ch06/expected/train-text-importance.block.md

# Deploy the package again, now carrying the trained model files.
vespa deploy --wait 300 chapters/ch06/app
(no file written)

# Retrieval mode, depth 400, three passes: the whole union is retrieved and
# ranked by the profile named.
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking first_stage --hits 400 --label first_stage --block headline --out chapters/ch06/expected/validation-first_stage.json > chapters/ch06/expected/validation-first_stage.block.md
chapters/ch06/expected/validation-first_stage.json
chapters/ch06/expected/validation-first_stage.block.md

.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text --hits 400 --label ltr_text --block headline --out chapters/ch06/expected/validation-ltr_text.json > chapters/ch06/expected/validation-ltr_text.block.md
chapters/ch06/expected/validation-ltr_text.json
chapters/ch06/expected/validation-ltr_text.block.md

.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_3x50 --hits 400 --label ltr_text_3x50 --block headline --out chapters/ch06/expected/validation-ltr_text_3x50.json > chapters/ch06/expected/validation-ltr_text_3x50.block.md
chapters/ch06/expected/validation-ltr_text_3x50.json
chapters/ch06/expected/validation-ltr_text_3x50.block.md

.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_3x200 --hits 400 --label ltr_text_3x200 --block headline --out chapters/ch06/expected/validation-ltr_text_3x200.json > chapters/ch06/expected/validation-ltr_text_3x200.block.md
chapters/ch06/expected/validation-ltr_text_3x200.json
chapters/ch06/expected/validation-ltr_text_3x200.block.md

.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text_grid --hits 400 --label ltr_text_grid --block headline --out chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/validation-ltr_text_grid.block.md
chapters/ch06/expected/validation-ltr_text_grid.json
chapters/ch06/expected/validation-ltr_text_grid.block.md

.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking first_stage --hits 400 --label first_stage --block headline --out chapters/ch06/expected/test-first_stage.json > chapters/ch06/expected/test-first_stage.block.md
chapters/ch06/expected/test-first_stage.json
chapters/ch06/expected/test-first_stage.block.md

.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking ltr_text --hits 400 --label ltr_text --block headline --out chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/test-ltr_text.block.md
chapters/ch06/expected/test-ltr_text.json
chapters/ch06/expected/test-ltr_text.block.md

# Rerank mode: judged pairs only, one pass.
.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking first_stage --hits 400 --mode rerank --passes 1 --label first_stage --block headline --out chapters/ch06/expected/validation-first_stage-rerank.json > chapters/ch06/expected/validation-first_stage-rerank.block.md
chapters/ch06/expected/validation-first_stage-rerank.json
chapters/ch06/expected/validation-first_stage-rerank.block.md

.venv/bin/python shared/tools/evaluate.py --split validation --retriever hybrid --ranking ltr_text --hits 400 --mode rerank --passes 1 --label ltr_text --block headline --out chapters/ch06/expected/validation-ltr_text-rerank.json > chapters/ch06/expected/validation-ltr_text-rerank.block.md
chapters/ch06/expected/validation-ltr_text-rerank.json
chapters/ch06/expected/validation-ltr_text-rerank.block.md

.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking first_stage --hits 400 --mode rerank --passes 1 --label first_stage --block headline --out chapters/ch06/expected/test-first_stage-rerank.json > chapters/ch06/expected/test-first_stage-rerank.block.md
chapters/ch06/expected/test-first_stage-rerank.json
chapters/ch06/expected/test-first_stage-rerank.block.md

.venv/bin/python shared/tools/evaluate.py --split test --retriever hybrid --ranking ltr_text --hits 400 --mode rerank --passes 1 --label ltr_text --block headline --out chapters/ch06/expected/test-ltr_text-rerank.json > chapters/ch06/expected/test-ltr_text-rerank.block.md
chapters/ch06/expected/test-ltr_text-rerank.json
chapters/ch06/expected/test-ltr_text-rerank.block.md

# Compare blocks, printed from the reports above without querying anything.
.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-vs-first-stage.block.md
chapters/ch06/expected/compare-validation-vs-first-stage.block.md

.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/test-first_stage.json chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/compare-test-vs-first-stage.block.md
chapters/ch06/expected/compare-test-vs-first-stage.block.md

.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/validation-first_stage-rerank.json chapters/ch06/expected/validation-ltr_text-rerank.json > chapters/ch06/expected/compare-validation-rerank-vs-first-stage.block.md
chapters/ch06/expected/compare-validation-rerank-vs-first-stage.block.md

.venv/bin/python shared/tools/compare.py --block comparison --baseline first_stage chapters/ch06/expected/test-first_stage-rerank.json chapters/ch06/expected/test-ltr_text-rerank.json > chapters/ch06/expected/compare-test-rerank-vs-first-stage.block.md
chapters/ch06/expected/compare-test-rerank-vs-first-stage.block.md

.venv/bin/python shared/tools/compare.py --block evaluations chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-evaluations.block.md
chapters/ch06/expected/compare-validation-evaluations.block.md

.venv/bin/python shared/tools/compare.py --block evaluations chapters/ch06/expected/test-first_stage.json chapters/ch06/expected/test-ltr_text.json > chapters/ch06/expected/compare-test-evaluations.block.md
chapters/ch06/expected/compare-test-evaluations.block.md

.venv/bin/python shared/tools/compare.py --block evaluations-latency chapters/ch06/expected/validation-first_stage.json chapters/ch06/expected/validation-ltr_text.json chapters/ch06/expected/validation-ltr_text_3x50.json chapters/ch06/expected/validation-ltr_text_3x200.json chapters/ch06/expected/validation-ltr_text_grid.json > chapters/ch06/expected/compare-validation-latency.block.md
chapters/ch06/expected/compare-validation-latency.block.md

# One worked query under each profile, the features the model read.
.venv/bin/python shared/tools/query.py --query "running shoes" --retriever hybrid --ranking ltr_text --hits 10 --block features > chapters/ch06/expected/features-running-shoes-ltr_text.block.md
chapters/ch06/expected/features-running-shoes-ltr_text.block.md

.venv/bin/python shared/tools/query.py --query "running shoes" --retriever hybrid --ranking first_stage --hits 10 --block features > chapters/ch06/expected/features-running-shoes-first_stage.block.md
chapters/ch06/expected/features-running-shoes-first_stage.block.md
