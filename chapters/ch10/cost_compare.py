"""What a task costs under the three ways of handing the agent the engine.

`surface_compare.py` asks whether a change of surface changed the answers.
This asks what each way cost per question, on the same questions: the tool
surface, the query surface shown the chapter's description
(`expected/skill.md`), and the query surface shown the engine's own
description (`expected/skill-vespa.md`) - and, when a fourth log is given,
the engine's description generated from the package with no `explanation`
lines (`expected/skill-vespa-plain.md`). Everything is read from the logs;
nothing is sent to the model or to the engine.

Per question, from the log's steps:

    prompt characters   `prompt_chars` summed over the question's model turns,
                        as the log records them: a turn sent a second time
                        after an empty reply (`retries` 1) is counted once,
                        the way the run sheet's totals count it
    tokens              each turn's `prompt_tokens_counted` (the lean copy's
                        count of the prompt under the o200k_base encoding,
                        `trajectory_lean.py`) plus WRAPPING_TOKENS for the
                        request itself, summed over the turns; on the two
                        logs that carry the API's own count this equals it
                        on every request (the report says so)
    cost                tokens x the price per million input tokens on the
                        run date (`--usd-per-million`, the run sheet's $2 by
                        default; the report records the price used); replies
                        are not priced
    tokens, the API's   `usage.prompt_tokens` summed over the turns, where
                        every turn of the log carries the provider's own
                        count (the loop records it from 2026-11-22 on); a
                        log without it has no value here, and the block
                        shows a dash
    cost, the API's     the API's tokens x the same price
    model turns         the number of steps: one request to the model each
    model time          `llm_ms` summed, in seconds: how long the provider
                        took to reply, as the loop timed it. The provider's
                        time, not this machine's
    engine time         `ms` summed, in milliseconds: the task's tool calls
                        as the loop timed them, re-runs included - the time
                        the latency block sums. In the report only: the runs
                        were made under different load (three at a time, or
                        alone), so the block does not compare it
    queries per task    `queries_issued`, as `eval_trajectory` counts it

The block has one row per way, with the mean over questions (and p50 / p95
for queries per task, as the summary block gives them), and rows of
differences taken question by question with a bootstrap interval, labelled
"real" when the interval stays on one side of zero and "inside the noise"
when it spans it: the chapter's description minus the tool surface, the
engine's description minus the chapter's, and, with the fourth log, the
engine's description without its explanation lines minus with them. Each
log is one pass of the model, so every row is a record, read and not
reproduced.

The logs must hold the same questions and agree on the planner, the
question shape, k, the split, the evidence mode, the seller boundary and the
model; the first must be the tool surface, the others the query surface
shown different descriptions.

Usage:
    python chapters/ch10/cost_compare.py --tools llm-tools-alternative-k3.jsonl \\
        --query llm-query-alternative-k3.jsonl \\
        --vespa llm-query-vespa-alternative-k3.jsonl \\
        --split test --block cost --out cost-compare-alternative-k3.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import builds            # noqa: E402
import deployed          # noqa: E402
import hostinfo          # noqa: E402
import metrics           # noqa: E402

import eval_trajectory   # noqa: E402
import surface_compare   # noqa: E402

USD_PER_MILLION = 2.0
# What the API counts on top of the prompt's own tokens for one request (the
# chat message framing and the structured-output schema the loop sends with
# every request, the same every time): on the 2,619 requests of the first log
# that carried `usage`, the API's `prompt_tokens` was the prompt's o200k_base
# count plus exactly this, with no exception; the second such log the same.
WRAPPING_TOKENS = 46
ENCODING = "o200k_base"

# the fields the three logs must agree on, read from each log's lines
AGREE = ("planner", "shape", "k", "split", "oracle_mode", "tenant", "model")
ARMS = ("tools", "query", "vespa")          # the fourth, "plain", when its log is given
LABELS = {"tools": "tool surface",
          "query": "query surface, the chapter's description",
          "vespa": "query surface, the engine's description",
          "plain": "query surface, the engine's description without its explanation lines"}
SURFACE = {"tools": "tools", "query": "query", "vespa": "query", "plain": "query"}
DIFFERENCES = (("query", "tools", "the chapter's description minus the tool surface"),
               ("vespa", "query", "the engine's description minus the chapter's"),
               ("plain", "vespa", "the engine's description without its explanation lines minus with them"))
MEASURES = ("prompt_chars", "tokens", "usd", "turns", "llm_s", "engine_ms", "queries")
API_MEASURES = ("api_tokens", "api_usd")   # present only where every turn carries `usage`

CAPTION = ("n = {n}. One pass of the model per row, a record. Differences question by "
           "question, with a bootstrap interval. Prompt characters are summed over a "
           "task's model turns as the log records them (a turn asked again after an "
           "empty reply counted once); tokens are each prompt's count under the "
           "{encoding} encoding plus the request's {wrap}-token wrapping, summed the same "
           "way, and cost is tokens x ${price:g} per million input tokens, replies not "
           "priced. Model time is the provider's, as the loop timed it. "
           "Queries per task: p50 / p95 as each run's summary block "
           "(`eval_trajectory.py --block summary`) gives them; their differences are taken "
           "here, question by question.")
API_CAPTION = (" Where a log carries the provider's own count of each request (`usage`, recorded "
               "by the loop from 2026-11-22 on), its prompt tokens per task and their cost at the "
               "same price stand beside the count{equal}; a log without it shows a dash.")


def per_question_costs(lines: list[dict], usd_per_million: float = USD_PER_MILLION
                       ) -> dict[str, dict[str, float]]:
    """measure -> question id -> value, each measure in the shape
    `metrics.bootstrap_delta` takes."""
    out: dict[str, dict[str, float]] = {m: {} for m in MEASURES}
    for x in lines:
        q = x["question_id"]
        turns = [s for s in x["steps"] if "prompt_chars" in s or "prompt" in s]
        chars = float(sum(s.get("prompt_chars", len(s.get("prompt") or "")) for s in turns))
        if any("prompt_tokens_counted" not in s for s in turns):
            raise SystemExit(f"question {q}: a model turn carries no `prompt_tokens_counted` "
                             "- re-make the lean copy with trajectory_lean.py, which counts "
                             "each prompt's tokens")
        tokens = float(sum(s["prompt_tokens_counted"] + WRAPPING_TOKENS for s in turns))
        out["prompt_chars"][q] = chars
        out["tokens"][q] = tokens
        out["usd"][q] = tokens * usd_per_million / 1e6
        out["turns"][q] = float(len(x["steps"]))
        out["llm_s"][q] = sum(float(s.get("llm_ms", 0.0)) for s in x["steps"]) / 1000.0
        out["engine_ms"][q] = sum(float(s["ms"]) for s in x["steps"] if "ms" in s)
    out["queries"] = surface_compare.per_question(lines, "queries_issued")
    out.update(api_per_question(lines, usd_per_million))
    return out


def api_per_question(lines: list[dict], usd_per_million: float = USD_PER_MILLION
                     ) -> dict[str, dict[str, float]]:
    """The API's own prompt tokens per question, and their cost, when every
    model turn of the log carries `usage`; otherwise empty (no value, not
    zero), so a log from before the loop recorded it compares on the
    estimate alone."""
    out: dict[str, dict[str, float]] = {m: {} for m in API_MEASURES}
    for x in lines:
        turns = [s for s in x["steps"] if "prompt_chars" in s or "prompt" in s]
        if not turns or any(not isinstance(s.get("usage"), dict)
                            or "prompt_tokens" not in s["usage"] for s in turns):
            return {m: {} for m in API_MEASURES}
        tokens = float(sum(s["usage"]["prompt_tokens"] for s in turns))
        out["api_tokens"][x["question_id"]] = tokens
        out["api_usd"][x["question_id"]] = tokens * usd_per_million / 1e6
    return out


def arms_of(logs: dict) -> tuple[str, ...]:
    return ARMS + (("plain",) if logs.get("plain") else ())


def _agreed(name: str, lines: list[dict]) -> dict:
    """The fields of AGREE as one log holds them; a log that does not hold
    one value per field throughout is refused."""
    held = {}
    for f in AGREE:
        values = {json.dumps(x.get(f), sort_keys=True) for x in lines}
        if len(values) != 1:
            raise SystemExit(f"the {name} log holds more than one {f}")
        held[f] = lines[0].get(f)
    return held


def compare(logs: dict[str, list[dict]], questions: dict[str, dict],
            usd_per_million: float = USD_PER_MILLION) -> dict:
    """logs: "tools" / "query" / "vespa" (/ "plain") -> the log's lines."""
    arms = arms_of(logs)
    for arm in arms:
        if not logs.get(arm):
            raise SystemExit(f"the {arm} log has no lines")
        got = logs[arm][0].get("surface")
        if got != SURFACE[arm]:
            raise SystemExit(f"the {arm} log is surface {got!r}, not {SURFACE[arm]!r}")
    held = {arm: _agreed(arm, logs[arm]) for arm in arms}
    differ = [f for f in AGREE if len({json.dumps(held[a][f], sort_keys=True)
                                       for a in arms}) != 1]
    if differ:
        raise SystemExit("the logs differ in more than the way the engine is handed over: "
                         + ", ".join(f"{f} " + " / ".join(repr(held[a][f]) for a in arms)
                                     for f in differ))
    described = [a for a in arms if a != "tools"]
    skills = {arm: (logs[arm][0].get("skill") or {}).get("sha256") for arm in described}
    if len(set(skills.values())) != len(described):
        raise SystemExit("two query-surface logs were shown the same description")
    ids = {arm: {x["question_id"] for x in logs[arm]} for arm in arms}
    if len({frozenset(v) for v in ids.values()}) != 1:
        raise SystemExit("the logs do not cover the same questions")

    per = {arm: per_question_costs(logs[arm], usd_per_million) for arm in arms}
    rows = {}
    for arm in arms:
        report = eval_trajectory.evaluate_log(logs[arm], questions)
        means = {m: sum(per[arm][m].values()) / len(per[arm][m]) for m in MEASURES}
        api = None
        if per[arm]["api_tokens"]:
            means.update({m: sum(per[arm][m].values()) / len(per[arm][m]) for m in API_MEASURES})
            tokens = sum(per[arm]["api_tokens"].values())
            api = {"prompt_tokens": tokens,
                   # the count plus the wrapping against the API's own, request by request
                   "counted_equals_api": all(
                       s["prompt_tokens_counted"] + WRAPPING_TOKENS == s["usage"]["prompt_tokens"]
                       for x in logs[arm] for s in x["steps"] if "prompt_tokens_counted" in s)}
        rows[arm] = {
            "label": LABELS[arm], "n": report["n"], "surface": report["surface"],
            "skill": logs[arm][0].get("skill"),
            "mean": means,
            "api": api,
            "engine_ms": metrics.percentiles(list(per[arm]["engine_ms"].values())),
            "queries_per_task": report["queries_per_task"],
            "queries_per_task_mean": report["queries_per_task_mean"],
            "totals": {"prompt_chars": sum(per[arm]["prompt_chars"].values()),
                       "tokens": sum(per[arm]["tokens"].values()),
                       "turns": sum(per[arm]["turns"].values()),
                       "llm_s": sum(per[arm]["llm_s"].values())},
        }
    deltas = []
    for b, a, words in DIFFERENCES:
        if b not in arms or a not in arms:
            continue
        delta = {m: metrics.bootstrap_delta(per[a][m], per[b][m]) for m in MEASURES}
        if per[a]["api_tokens"] and per[b]["api_tokens"]:
            delta.update({m: metrics.bootstrap_delta(per[a][m], per[b][m])
                          for m in API_MEASURES})
        deltas.append({"b": b, "a": a, "label": words, "delta": delta})
    return {"rows": rows, "arms": list(arms), "differences": deltas, **held["tools"],
            "encoding": ENCODING, "wrapping_tokens_per_request": WRAPPING_TOKENS,
            "usd_per_million_input_tokens": usd_per_million}


def _plain(x: dict, places: int) -> str:
    return (f"{x['delta']:+,.{places}f} [{x['lo']:+,.{places}f}, {x['hi']:+,.{places}f}], "
            + ("real" if x["significant"] else "inside the noise"))


def block(result: dict) -> str:
    arms = result.get("arms", list(ARMS))
    api = any(result["rows"][a].get("api") for a in arms)
    head_api = (" tokens per task, the API's count | "
                "cost per task by that count, $ |" if api else "")
    head = ["| | prompt characters per task | tokens per task | "
            "cost per task, $ |" + head_api + " model turns per task | "
            "model time per task, s | queries per task, p50 / p95 |",
            "|---|---|---|---|" + ("---|---|" if api else "") + "---|---|---|"]
    rows = []
    for arm in arms:
        r = result["rows"][arm]
        m, q = r["mean"], r["queries_per_task"]
        cells = [r["label"], f"{m['prompt_chars']:,.0f}", f"{m['tokens']:,.0f}", f"{m['usd']:.3f}"]
        if api:
            cells += ([f"{m['api_tokens']:,.0f}", f"{m['api_usd']:.3f}"] if r.get("api") else ["—", "—"])
        cells += [f"{m['turns']:.2f}", f"{m['llm_s']:.1f}",
                  f"{q.get('p50', 0):g} / {q.get('p95', 0):g}"]
        rows.append("| " + " | ".join(cells) + " |")
    for d in result["differences"]:
        x = d["delta"]
        cells = [d["label"], _plain(x["prompt_chars"], 0), _plain(x["tokens"], 0),
                 _plain(x["usd"], 3)]
        if api:
            cells += ([_plain(x["api_tokens"], 0), _plain(x["api_usd"], 3)]
                      if "api_tokens" in x else ["—", "—"])
        cells += [_plain(x["turns"], 2), _plain(x["llm_s"], 1), _plain(x["queries"], 2) + " (mean)"]
        rows.append("| " + " | ".join(cells) + " |")
    n = result["rows"]["tools"]["n"]
    counted = [a for a in arms if result["rows"][a].get("api")]
    equal = all(result["rows"][a]["api"]["counted_equals_api"] for a in counted)
    equal_words = (" — the two agree on every request of " +
                   ("every such row" if len(counted) > 1 else "that row")) if (counted and equal) else ""
    return "\n".join(head + rows) + "\n\n" + CAPTION.format(
        n=n, encoding=result["encoding"], wrap=result["wrapping_tokens_per_request"],
        price=result["usd_per_million_input_tokens"]) + (
        API_CAPTION.format(equal=equal_words) if api else "") + "\n"


BLOCKS = {"cost": block}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tools", type=Path, required=True, help="trajectories, the tool surface")
    ap.add_argument("--query", type=Path, required=True,
                    help="trajectories, the query surface on the chapter's description")
    ap.add_argument("--vespa", type=Path, required=True,
                    help="trajectories, the query surface on the engine's description")
    ap.add_argument("--vespa-plain", type=Path, default=None,
                    help="trajectories, the query surface on the engine's description "
                         "generated with no explanation lines (optional, a fourth row)")
    ap.add_argument("--build", type=Path, default=None)
    ap.add_argument("--split", required=True, choices=builds.SPLITS,
                    help="which split's question file; no default")
    ap.add_argument("--questions", type=Path, default=None)
    ap.add_argument("--usd-per-million", type=float, default=USD_PER_MILLION,
                    help="price per million input tokens on the run date (default: %(default)s)")
    ap.add_argument("--block", choices=sorted(BLOCKS), required=True)
    ap.add_argument("--out", type=Path, default=None, help="write the comparison JSON here")
    args = ap.parse_args(argv)

    build = args.build or builds.latest()
    questions = eval_trajectory.load_questions(build, args.split, args.questions)
    paths = {"tools": args.tools, "query": args.query, "vespa": args.vespa}
    if args.vespa_plain:
        paths["plain"] = args.vespa_plain
    logs = {arm: eval_trajectory.load_lines(p) for arm, p in paths.items()}
    if any(logs[arm][0].get("split") not in (None, args.split) for arm in paths if logs[arm]):
        raise SystemExit(f"a log was run on another split than {args.split}")
    result = compare(logs, questions, args.usd_per_million)
    first = logs["tools"][0]
    report = {"build": builds.meta(build)["build_id"], "split": args.split,
              deployed.FIELD: first.get(deployed.FIELD, "not recorded"),
              "vespa": first.get("vespa"),
              "logs": {arm: {"file": paths[arm].name,
                             "dates": sorted({x.get("date") for x in logs[arm]
                                              if x.get("date")})}
                       for arm in paths},
              **result, "host": hostinfo.collect()}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n")
        print(f"wrote {args.out}", file=sys.stderr)
    print(BLOCKS[args.block](result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
