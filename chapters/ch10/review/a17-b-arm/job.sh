#!/bin/bash
# The B arm (D193 (2)): the engine's description with no explanation lines, two rows, one after the other,
# alone on vespa-book-ch10-8788 (8.788.13, the plain package deployed as session 13). Each row: the run,
# then, if any line carries an error, the gap file, the second pass and the splice (COMMANDS.md's three
# commands), then the lean copy. Timings to this folder; stderr to review/logs/.
set -u
cd "$(dirname "$0")/../../../.."
B=builds/esci-us-hard-book-s42-kdd-v4/trajectories
T=chapters/ch10/review/a17-b-arm/timings.log
for shape in alternative brands; do
  name=llm-query-vespa-plain-$shape-k3
  echo "== $(date '+%F %T') start $name" >> $T
  .venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill-vespa-plain.md --shape $shape --k 3 --out $B/$name.jsonl > chapters/ch10/review/logs/$name.stderr 2>&1
  echo "== $(date '+%F %T') end $name exit $? lines $(wc -l < $B/$name.jsonl)" >> $T
  errs=$(.venv/bin/python -c 'import json,sys; print(sum(1 for l in open(sys.argv[1]) if json.loads(l)["error"]))' $B/$name.jsonl)
  echo "   error lines: $errs" >> $T
  if [ "$errs" != 0 ]; then
    .venv/bin/python -c 'import json,sys; log,src,out=sys.argv[1:]; ids={json.loads(l)["question_id"] for l in open(log) if json.loads(l)["error"]}; open(out,"w").writelines(l for l in open(src) if l.strip() and json.loads(l)["question_id"] in ids)' $B/$name.jsonl builds/esci-us-hard-book-s42-kdd-v4/multihop_test.jsonl chapters/ch10/review/gaps/$name.jsonl
    echo "== $(date '+%F %T') second pass $name" >> $T
    .venv/bin/python chapters/ch10/agent_loop.py --split test --planner llm --limit 872 --surface query --skill chapters/ch10/expected/skill-vespa-plain.md --shape $shape --k 3 --questions chapters/ch10/review/gaps/$name.jsonl --out $B/$name-gaps.jsonl > chapters/ch10/review/logs/gaps-$name.stderr 2>&1
    cp $B/$name.jsonl $B/$name.before-splice.jsonl
    .venv/bin/python -c 'import json,sys; full,gaps=sys.argv[1:]; new={json.loads(l)["question_id"]:{**json.loads(l),"second_pass":True} for l in open(gaps)}; lines=[json.loads(l) for l in open(full)]; open(full,"w").write("".join(json.dumps(new.get(x["question_id"],x),ensure_ascii=False)+"\n" for x in lines))' $B/$name.jsonl $B/$name-gaps.jsonl
    echo "== $(date '+%F %T') spliced $name; error lines after: $(.venv/bin/python -c 'import json,sys; print(sum(1 for l in open(sys.argv[1]) if json.loads(l)["error"]))' $B/$name.jsonl)" >> $T
  fi
  .venv/bin/python chapters/ch10/trajectory_lean.py $B/$name.jsonl --out chapters/ch10/expected/trajectories/$name.jsonl >> $T 2>&1
  echo "== $(date '+%F %T') lean $name done" >> $T
done
echo "== $(date '+%F %T') B arm done" >> $T
