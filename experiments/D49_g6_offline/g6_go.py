"""Applies the go rule (``g6_go_rule``; draft v3.1 §5.3) to the records of the preparation solves (UNSCORED; PROPOSAL; NOT IN FORCE).

  python experiments/D49_g6_offline/g6_go.py --trials LIST1.json LIST2.json ... [--base DIR] [--attempt-registry FILE]

Nobody tells the program which solves exist: it takes every preparation run from the attempt registry and needs the trial list of each.
It reads the records itself, after the combined verdict of each run (both scorers, all hashes, evidence of every crash). It REFUSES
(exit 2, nothing written) if
  * a registered preparation run has no list given (a run or a crash would be left out), or a list belongs to no registered run;
  * a list was run twice, or a seed, a draw or a record appears twice;
  * a run is not finished, or its verdict is INVALID or RERUN_REQUIRED (missing, altered or relabelled records, missing evidence);
  * a list does not carry the pose log and the interruption rule (a repeat without the log is reported, not counted);
  * there are not yet ``NEED`` records (six short solves, one long), or more than that: no solve can be added to improve the count;
  * a decision was already written: it is final.
Otherwise it prints the crashes first, then the counts, then "go" or "stop" (exit 0 or 1), writes the result (never overwritten) and logs its
SHA-256 in the registry. ``start_problems``: a scored start needs that result, named by its SHA-256 in the registered list; a list
with long solves needs "go".

Limits: as ``g6_interruptions`` (registry and heads file rewritten together; records opened by hand). Runs that were never
declared in this registry cannot be seen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_go_rule as RULE  # noqa: E402
import g6_interruptions as IN  # noqa: E402

NEED = {"random_moves": 6, "uniform_state": 1}          # records per stage: six short solves and one long one
LONG_STAGE = "uniform_state"
KIND, SCHEMA, RESULT_NAME = "go_result", "g6-go-result-v1", "g6_go_result.json"


class Refused(Exception):
    pass


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def preparation_runs(lines: list[dict]) -> list[dict]:
    """Declared runs that are neither scored nor a reproducibility re-run."""
    return [x for x in lines if "registered_list_sha256" in x and x.get("mode") == "smoke" and not x.get("r10_log")
            and x.get("kind") != "rerun_reattempt"]


def _solves(doc: dict, out: Path, reg_path: Path, base: Path, lines: list[dict], attempt_id, verdict_kw: dict) -> tuple[list, dict]:
    """The begun solves of one run, read from its records after its verdict; (solves, crashes)."""
    import g6_combined as GC
    import g6_exec as X
    import g6_verdict as V
    try:
        v = GC.combined_verdict(out, doc, base, attempt_registry=reg_path, **verdict_kw)
    except X.Refusal as e:
        raise Refused(f"{out.name}: {e}") from e
    if v["combined_status"] != "REPORTED":
        why = (v["primary"].get("integrity_problems") or []) + (v["comparison"].get("disagreements") or [])
        raise Refused(f"{out.name}: the verdict is {v['combined_status']}, not REPORTED {why[:3]}")
    logged = {(x.get("exp"), x.get("tid")): x.get("record_sha256") for x in lines
              if x.get("kind") == "run_record" and x.get("of_attempt") == attempt_id}
    causes = {(x["exp"], x["tid"]): x["cause"] for x in v["interruptions"]["attempts"]}       # the last one of each solve
    solves, ops, failed = [], 0, 0
    for t in doc["trials"]:
        k, p = (t["exp"], t["tid"]), v["primary"]["trials"][t["tid"]]
        s = {"list": attempt_id, "exp": k[0], "tid": k[1], "seed": t["seed"], "draw_seed": t["draw_seed"], "stage": V.stage_of(t),
             "record": "pass" in p, "record_sha256": None, "ops": 0, "failed_ops": 0, "solved": False, "own_crash": False}
        if p.get("status") == "NOT_STARTED":
            continue
        if s["record"]:
            data = (Path(out) / k[0] / f"{k[1]}.json").read_bytes()
            if logged.get(k) != _sha(data):
                raise Refused(f"{k[1]}: the record is not the one logged in the attempt registry")
            e = V.evaluate_solve(json.loads(data), t)["exposures"]
            s.update(record_sha256=_sha(data), ops=sum(x["exposed"] for x in e.values()), failed_ops=sum(x["failed"] for x in e.values()),
                     solved=p["pass"] is True)
            ops, failed = ops + s["ops"], failed + s["failed_ops"]
        else:
            s["own_crash"] = causes.get(k) == "internal"
        solves.append(s)
    per = [b["per_op"]["all_ops"] for b in v["primary"]["aggregate"]["per_stage"].values()]
    if (sum(x["exposed"] for x in per), sum(x["failed"] for x in per)) != (ops, failed):
        raise Refused(f"{out.name}: my count of operations differs from the verdict's")
    return solves, v["crashes"]


def evaluate(docs: list[dict], reg_path: Path, base: Path, **verdict_kw) -> dict:
    """The result document, or Refused."""
    import g6_integrity as GI
    reg_path = Path(reg_path)
    probs = GI.registry_problems(reg_path)
    if probs:
        raise Refused("attempt registry: " + "; ".join(probs))
    lines = GI.read_registry(reg_path)
    if any(x.get("kind") == KIND for x in lines):
        raise Refused("the go rule was already applied; its result is final")
    runs = preparation_runs(lines)
    by_sha = {GI.registered_list_sha256(d): d for d in docs}
    if len(by_sha) != len(docs):
        raise Refused("a trial list is given twice")
    shas = [x["registered_list_sha256"] for x in runs]
    if len(set(shas)) != len(shas):
        raise Refused("a trial list was run twice: a repeat is not a preparation solve")
    left = [x.get("folder") for x in runs if x["registered_list_sha256"] not in by_sha]
    if left:
        raise Refused(f"registered preparation run(s) without their trial list, nothing may be left out: {left}")
    if set(by_sha) - set(shas):
        raise Refused("a given trial list belongs to no registered preparation run")
    solves, repeats, crashes = [], [], {"of_our_own": 0, "outside": 0, "unproven": 0}
    for x in runs:
        d = by_sha[x["registered_list_sha256"]]
        cfg = d.get("config") or {}
        if cfg.get("interruption_rule") != IN.RULE:
            raise Refused(f"{x.get('folder')}: the list does not carry the interruption rule")
        s, c = _solves(d, Path(x["folder"]), reg_path, Path(base), lines, x["attempt_id"], verdict_kw)
        for q in crashes:
            crashes[q] += c[q]
        if cfg.get("pose_log") is True:
            solves += s
        else:
            repeats += s
    for f in ("seed", "draw_seed", "record_sha256"):
        v = [s[f] for s in solves if s[f] is not None]
        if len(set(v)) != len(v):
            raise Refused(f"the same {f} appears twice among the preparation solves")
    extra = sorted({s["seed"] for s in repeats} - {s["seed"] for s in solves})
    if extra:
        raise Refused(f"solve(s) without the pose log that repeat no counted solve: {extra}")
    have = {st: sum(1 for s in solves if s["record"] and s["stage"] == st) for st in {*NEED, *(s["stage"] for s in solves)}}
    if any(have[st] < n for st, n in NEED.items()):
        raise Refused(f"not yet: records per stage {have}, needed {NEED}; a solve without a record is replaced by another one")
    if have != {**dict.fromkeys(have, 0), **NEED}:
        raise Refused(f"more records than planned: {have}, planned {NEED}; none can be added to improve the count")
    d = RULE.decide(solves)
    n = d["operations"]
    return {"schema": SCHEMA, "crashes": crashes,
            "crash_statement": f"Crashes in all preparation runs: {crashes['of_our_own']} of our own, {crashes['outside']} from outside, "
                               f"{crashes['unproven']} unproven.",
            "decision": "go" if d["go"] else "stop", "operations": n, "failures": d["failures"],
            "allowed_failures": RULE.allowed_failures(n) if n else None, "min_operations": RULE.MIN_OPS, "reasons": d["reasons"],
            "solves_begun": len(solves), "solves_without_record": d["without_record"], "solves": solves, "repeats_not_counted": repeats,
            "registry_sha256_before": _sha(reg_path.read_bytes()),
            "code_sha256": {f: _sha((HERE / f).read_bytes()) for f in ("g6_go.py", "g6_go_rule.py")}}


def write(result: dict, reg_path: Path, time: str) -> tuple[Path, str]:
    """The result beside the registry (never overwritten) and its SHA-256 in the registry."""
    import g6_integrity as GI
    path = Path(reg_path).with_name(RESULT_NAME)
    data = json.dumps(result, indent=1, sort_keys=True).encode()
    with open(path, "xb") as f:
        f.write(data)
    GI._append_registry(Path(reg_path), {"seq": len(GI.read_registry(Path(reg_path))) + 1, "kind": KIND, "time": time,
                                         "file": path.name, "result_sha256": _sha(data), "decision": result["decision"],
                                         "operations": result["operations"], "failures": result["failures"]})
    return path, _sha(data)


def start_problems(doc: dict, reg_path: Path) -> list[str]:
    """Scored lists under the interruption rule only. Checked before a start and again by the verdict."""
    if not IN.required(doc) or doc.get("mode") != "scored":
        return []
    import g6_integrity as GI
    import g6_verdict as V
    reg_path, want = Path(reg_path), (doc.get("config") or {}).get("go_result_sha256")
    if not want:
        return ["go rule: the registered list names no result (config.go_result_sha256); g6_go.py writes it"]
    lines = GI.read_registry(reg_path)
    mine = [x for x in lines if x.get("kind") == KIND]
    if len(mine) != 1 or mine[0].get("result_sha256") != want:
        return [f"go rule: the attempt registry holds {len(mine)} result(s), not exactly the one named by the list"]
    try:
        data = reg_path.with_name(str(mine[0].get("file"))).read_bytes()
        r = json.loads(data)
    except (OSError, ValueError) as e:
        return [f"go rule: result file missing or unreadable ({type(e).__name__})"]
    p = [] if _sha(data) == want else ["go rule: the result file was altered"]
    logged = {x.get("record_sha256") for x in lines[:lines.index(mine[0])] if x.get("kind") == "run_record"}
    if any(s["record"] and s["record_sha256"] not in logged for s in r.get("solves", [])):
        p.append("go rule: a record behind the result is not in the attempt registry")
    if LONG_STAGE in {V.stage_of(t) for t in doc.get("trials") or []} and r.get("decision") != "go":
        p.append(f"go rule: the decision is {r.get('decision')!r}: no long registered solves under this plan")
    return p


def main(argv=None) -> int:
    import g6_exec as X
    import g6_integrity as GI
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--trials", type=Path, nargs="+", required=True, help="the trial lists of ALL preparation runs")
    ap.add_argument("--base", type=Path, default=X.REPO)
    ap.add_argument("--attempt-registry", type=Path, default=GI.registry_path(X.REPO))
    a = ap.parse_args(argv)
    try:
        r = evaluate([json.loads(p.read_text(encoding="utf-8")) for p in a.trials], a.attempt_registry, a.base)
        path, sha = write(r, a.attempt_registry, X.R4._now())
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED, no decision: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print(r["crash_statement"])
    print(f"Solves begun: {r['solves_begun']}, without a record: {r['solves_without_record']}. Operations: {r['operations']} (at least "
          f"{r['min_operations']}). Failures: {r['failures']} (at most {r['allowed_failures']}).")
    for x in r["reasons"]:
        print(f"  - {x}")
    print(f"Decision: {r['decision']}")
    print(f"Result: {path}, SHA-256 {sha}")
    return 0 if r["decision"] == "go" else 1


if __name__ == "__main__":
    sys.exit(main())
