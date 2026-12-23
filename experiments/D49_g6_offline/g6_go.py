"""Applies the go rule (``g6_go_rule``; draft v3.1 §5.3) to the records of the preparation solves (UNSCORED; PROPOSAL; NOT IN FORCE).

  python experiments/D49_g6_offline/g6_go.py --trials LIST1.json LIST2.json ...     decide on the current set
  python experiments/D49_g6_offline/g6_go.py --new-set --reason "what was repaired"   start the second set after a code repair

ONE REGISTRY. Only the repository's attempt registry (``registry_of_record``) counts, for the decision and for a scored start. It is
committed, and every committed version must be a beginning of the present one (``history_problems``), so a new or shortened registry
cannot hide earlier entries.

SETS. A set is seven preparation solves on one code. A repair of the code ends the set, decided or not, and starts another one with new
seeds; the repair is named by its reason, the commits and the changed files. There are at most ``MAX_SETS`` sets; after that only a new
decision of the user helps. The report shows the earlier set first. Apply the rule before any other change of the code.

THE CURRENT SET. The program takes every preparation run from the registry, needs the trial list of each, and reads the records itself
after the combined verdict of the run. It REFUSES (exit 2, nothing written) if
  * a registered run has no list given, or a list belongs to no registered run of this set, or a list was run twice;
  * a seed, a draw or a record appears twice, or a seed was used in the earlier set;
  * a run is not finished, or its verdict is INVALID or RERUN_REQUIRED (missing, altered or relabelled records, missing evidence);
  * the runs differ in code or settings, or a solve used another hold than ``HOLD``;
  * a list does not carry the pose log and the interruption rule (a repeat without the log is reported, not counted);
  * there are not yet ``NEED`` records, or more than that. Short and long are read from the turns of the solve, not from its label;
  * the set was already decided: that is final.
Otherwise it prints the earlier set, the crashes, the counts, then "go" or "stop" (exit 0 or 1), writes the result (never overwritten)
and logs its SHA-256 in the registry.

A SCORED START (``start_problems``) needs the result of the last set, named by its SHA-256 in the registered list, and the same code (apart from
the ``SWITCHES`` of the freeze), settings and hold. Every solve that is not short needs "go". Preparation runs after the decision must be named in the
list (``runs_after_go``).

Limits: as ``g6_interruptions``; and solves that never went through the G6 runner cannot be seen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_go_rule as RULE  # noqa: E402
import g6_interruptions as IN  # noqa: E402

NEED = {"short": 6, "long": 1}                          # records: six short solves and one long one
SHORT_TURNS, LONG_TURNS = (8, 10), (16, 30)              # planned turns of a solve (10-move scrambles; random states)
SHORT_KIND, SHORT_LENGTH = "random_moves", 10
HOLD = "c1"
MAX_SETS = 2
KIND, SET_KIND, SCHEMA = "go_result", "go_set", "g6-go-result-v2"
SETTINGS = ("retry_max_tour", "seed_guard", "pose_log", "interruption_rule", "void_policy", "failure_reason_map", "workers")
SWITCHES = {"g6_exec.py": ("G6_FROZEN", "REAL_EXECUTION_ENABLED", "RESUME_ENABLED"), "g6_integrity.py": ("REGISTERED_LIST_SHA256",),
            "g6_rerun.py": ("NO_RECORD_RERUN_RULE",)}   # one line each; set at the freeze, left out of the code comparison


class Refused(Exception):
    pass


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# ---- the one registry ----------------------------------------------------------------------------------------------------
def registry_of_record() -> Path:
    import g6_integrity as GI
    return GI.registry_path(GI.REPO)


def not_of_record(reg_path: Path) -> list[str]:
    want = registry_of_record()
    return [] if Path(reg_path).resolve() == Path(want).resolve() else [
        f"{reg_path} is not the registry of record {want}: only the repository's own attempt registry counts for G6"]


def history_problems(reg_path: Path, git, committed: bool) -> list[str]:
    """Every committed version of the registry (any branch) is a beginning of the present file. ``committed``: the present file must also be
    the one in HEAD. ``git``: read-only callable returning text."""
    reg_path = Path(reg_path)
    now = reg_path.read_text(encoding="utf-8") if reg_path.exists() else ""
    try:
        top = Path(git("rev-parse", "--show-toplevel").strip())
        rel = reg_path.resolve().relative_to(top.resolve()).as_posix()
        commits = git("log", "--all", "--format=%H", "--", rel).split()
        p = [f"attempt registry: its version in commit {c[:12]} is not the beginning of the present file (entries were removed or changed)"
             for c in commits if not _holds(git, c, rel, now)]
        if committed and (not commits or git("show", f"HEAD:{rel}").rstrip("\n") != now.rstrip("\n")):
            p.append("attempt registry: the present file is not committed; commit it first")
        return p
    except Exception as e:  # noqa: BLE001  (git not readable: refuse rather than assume)
        return [f"attempt registry: its history cannot be read ({type(e).__name__}: {e})"]


def _holds(git, commit: str, rel: str, now: str) -> bool:
    if not git("ls-tree", "--name-only", commit, "--", rel).strip():
        return False                                  # the file was deleted in that commit
    old = git("show", f"{commit}:{rel}").rstrip("\n")
    return now == old or now.startswith(old + "\n") or not old


# ---- sets --------------------------------------------------------------------------------------------------------------------
def sets(lines: list[dict]) -> list[dict]:
    """[{"set": number, "opened": go_set line or None, "lines": registry lines of the set}]"""
    out = [{"set": 1, "opened": None, "lines": []}]
    for x in lines:
        if x.get("kind") == SET_KIND:
            out.append({"set": len(out) + 1, "opened": x, "lines": []})
        else:
            out[-1]["lines"].append(x)
    return out


def preparation_runs(lines: list[dict]) -> list[dict]:
    """Declared runs that are neither scored nor a reproducibility re-run."""
    return [x for x in lines if "registered_list_sha256" in x and x.get("mode") == "smoke" and not x.get("r10_log")
            and x.get("kind") != "rerun_reattempt"]


def result_of(s: dict) -> dict | None:
    return next((x for x in s["lines"] if x.get("kind") == KIND), None)


def _manifest(run: dict) -> dict:
    try:
        m = json.loads((Path(run["folder"]) / "MANIFEST.json").read_text(encoding="utf-8"))
        return m if isinstance(m, dict) else {}
    except (OSError, ValueError, KeyError):
        return {}


def _crashes(lines: list[dict], ids: set) -> dict:
    c = [x.get("cause") for x in lines if x.get("kind") == IN.RUN_INTERRUPTION and x.get("of_attempt") in ids]
    return {"of_our_own": c.count("internal"), "outside": c.count("external"), "unproven": c.count("unproven")}


def earlier_set(s: dict, then: dict) -> dict:
    """The report of a closed set, from the registry and its records (each checked against its logged SHA-256, scored with today's code).
    ``then``: the line that opened the next set."""
    import g6_verdict as V
    runs = preparation_runs(s["lines"])
    r, ids, solves, unread = result_of(s), {x["attempt_id"] for x in runs}, [], []
    for run in runs:
        man = {(t.get("exp"), t.get("tid")): t for t in _manifest(run).get("trials") or []}
        for x in s["lines"]:
            if x.get("kind") != "run_record" or x.get("of_attempt") != run["attempt_id"]:
                continue
            k = (x.get("exp"), x.get("tid"))
            try:
                data = (Path(run["folder"]) / str(k[0]) / f"{k[1]}.json").read_bytes()
                if _sha(data) != x.get("record_sha256"):
                    raise ValueError("altered")
                e = V.evaluate_solve(json.loads(data), man.get(k))
                solves.append({"tid": k[1], "solved": bool(e["pass"]), "ops": sum(y["exposed"] for y in e["exposures"].values()),
                               "failed_ops": sum(y["failed"] for y in e["exposures"].values())})
            except (OSError, ValueError, KeyError, TypeError) as err:
                unread.append(f"{k[1]}: {type(err).__name__}")
    return {"set": s["set"], "ended_as": f"decided: {r['decision']}" if r else "abandoned", "reason": then.get("reason"),
            "commits": [then.get("from_commit"), then.get("to_commit")], "files_changed": then.get("files_changed"),
            "runs": [x.get("folder") for x in runs], "crashes": _crashes(s["lines"], ids), "records": len(solves) + len(unread),
            "solved": sum(x["solved"] for x in solves), "operations": sum(x["ops"] for x in solves),
            "failed_operations": sum(x["failed_ops"] for x in solves), "records_not_readable": unread,
            "result_sha256": r.get("result_sha256") if r else None}


def comparable(name: str, text: str) -> str:
    """SHA-256 of a source file without its freeze switches (whole one-line assignments)."""
    for n in SWITCHES.get(Path(name).name, ()):
        text = re.sub(rf"^{n}\b[^\n]*=[^\n]*\n", "", text, flags=re.M)
    return _sha(text.replace("\r\n", "\n").encode())


def code_now() -> dict:
    import g6_integrity as GI
    return {f: comparable(f, (GI.REPO / f).read_text(encoding="utf-8")) for f in GI.pinned_code_files(GI.REPO)}


def new_set(reg_path: Path, reason: str, time: str, git) -> dict:
    """Opens the second set. Needs a real change of the pinned code since the last run of the set that ends."""
    import g6_integrity as GI
    reg_path = Path(reg_path)
    lines = GI.read_registry(reg_path)
    ss = sets(lines)
    if len(ss) >= MAX_SETS:
        raise Refused(f"{len(ss)} sets have been started, at most {MAX_SETS} are allowed; more needs a new decision of the user")
    if len((reason or "").split()) < 3:
        raise Refused("name the repair: --reason needs a sentence")
    runs = preparation_runs(ss[-1]["lines"])
    if not runs:
        raise Refused("the current set has no run yet: there is nothing to end")
    old = str(_manifest(runs[-1]).get("commit") or "").split("+")[0]
    head = git("rev-parse", "HEAD").strip()
    if not old:
        raise Refused("the commit of the last run cannot be read from its manifest")
    files = sorted(GI.pinned_code_files(GI.REPO))
    if git("status", "--porcelain", "--", *files).strip():
        raise Refused("the pinned code has uncommitted changes; commit the repair first")
    changed = []
    for f in files:
        there = git("ls-tree", "--name-only", old, "--", f).strip()
        if not there or comparable(f, git("show", f"{old}:{f}") + "\n") != comparable(f, git("show", f"{head}:{f}") + "\n"):
            changed.append(f)
    if not changed:
        raise Refused(f"the code has not changed between {old[:12]} and {head[:12]} (freeze switches do not count): a set is not "
                      "started again without a repair")
    return GI._append_registry(reg_path, {"seq": len(lines) + 1, "kind": SET_KIND, "set": len(ss) + 1, "reason": reason, "time": time,
                                          "ends_set": "decided: " + result_of(ss[-1])["decision"] if result_of(ss[-1]) else "abandoned",
                                          "from_commit": old, "to_commit": head, "files_changed": changed})


# ---- one solve ----------------------------------------------------------------------------------------------------------------
def length_class(t: dict, rec: dict | None = None) -> str:
    """"short", "long" or "between", from the turns: of the record's planned operations if there is one, else of the solution."""
    n = None
    if isinstance(rec, dict) and rec.get("ops"):
        n = sum(1 for o in rec["ops"] if str(o).startswith("turn:"))
    elif isinstance(t.get("solution"), str) and t["solution"].split():
        n = len(t["solution"].split())
    if n is None:
        return "unknown"
    return "short" if SHORT_TURNS[0] <= n <= SHORT_TURNS[1] else "long" if LONG_TURNS[0] <= n <= LONG_TURNS[1] else "between"


def is_short_registered(t: dict) -> bool:
    """A registered solve that may run without "go": every length that is known says short, and the draw is a ten-move scramble."""
    d = t.get("draw_rule") if isinstance(t.get("draw_rule"), dict) else {}
    lengths = [d.get("length")] + [len(x.split()) for x in (t.get("solution"), (t.get("scramble") or {}).get("moves"))
                                   if isinstance(x, str) and x.split()]
    return d.get("kind") == SHORT_KIND and all(isinstance(n, int) and 1 <= n <= SHORT_LENGTH for n in lengths)


def _solves(doc: dict, run: dict, reg_path: Path, base: Path, lines: list[dict], verdict_kw: dict) -> tuple[list, dict]:
    """The begun solves of one run, read from its records after its verdict; (solves, crashes)."""
    import g6_combined as GC
    import g6_exec as X
    import g6_verdict as V
    out, aid = Path(run["folder"]), run["attempt_id"]
    try:
        v = GC.combined_verdict(out, doc, base, attempt_registry=reg_path, **verdict_kw)
    except X.Refusal as e:
        raise Refused(f"{out.name}: {e}") from e
    if v["combined_status"] != "REPORTED":
        why = (v["primary"].get("integrity_problems") or []) + (v["comparison"].get("disagreements") or [])
        raise Refused(f"{out.name}: the verdict is {v['combined_status']}, not REPORTED {why[:3]}. If the code was repaired since this run, "
                      "the set has ended: start a new one (--new-set)")
    logged = {(x.get("exp"), x.get("tid")): x.get("record_sha256") for x in lines
              if x.get("kind") == "run_record" and x.get("of_attempt") == aid}
    causes = {(x["exp"], x["tid"]): x["cause"] for x in v["interruptions"]["attempts"]}       # the last one of each solve
    solves, ops, failed = [], 0, 0
    for t in doc["trials"]:
        k, p, rec = (t["exp"], t["tid"]), v["primary"]["trials"][t["tid"]], None
        if p.get("status") == "NOT_STARTED":
            continue
        s = {"run": aid, "exp": k[0], "tid": k[1], "seed": t["seed"], "draw_seed": t["draw_seed"], "label": V.stage_of(t), "hold": t["hold"],
             "record": "pass" in p, "record_sha256": None, "ops": 0, "failed_ops": 0, "solved": False, "not_outside": False}
        if s["record"]:
            data = (out / k[0] / f"{k[1]}.json").read_bytes()
            if logged.get(k) != _sha(data):
                raise Refused(f"{k[1]}: the record is not the one logged in the attempt registry")
            rec = json.loads(data)
            e = V.evaluate_solve(rec, t)["exposures"]
            s.update(record_sha256=_sha(data), ops=sum(x["exposed"] for x in e.values()), failed_ops=sum(x["failed"] for x in e.values()),
                     solved=p["pass"] is True, hold=rec.get("hold", t["hold"]))
            ops, failed = ops + s["ops"], failed + s["failed_ops"]
        else:
            s["not_outside"] = causes.get(k) != "external"           # own, unproven, or stopped by somebody (signal 15): a failure
        s["length"] = length_class(t, rec)
        if s["hold"] != HOLD or t["hold"] != HOLD:
            raise Refused(f"{k[1]}: hold {s['hold']!r}; only {HOLD!r} counts")
        solves.append(s)
    per = [b["per_op"]["all_ops"] for b in v["primary"]["aggregate"]["per_stage"].values()]
    if (sum(x["exposed"] for x in per), sum(x["failed"] for x in per)) != (ops, failed):
        raise Refused(f"{out.name}: my count of operations differs from the verdict's")
    return solves, v["crashes"]


# ---- the decision ---------------------------------------------------------------------------------------------------------------
def evaluate(docs: list[dict], reg_path: Path, base: Path, **verdict_kw) -> dict:
    """The result document for the current set, or Refused."""
    import g6_integrity as GI
    reg_path = Path(reg_path)
    probs = GI.registry_problems(reg_path)
    if probs:
        raise Refused("attempt registry: " + "; ".join(probs))
    lines = GI.read_registry(reg_path)
    ss = sets(lines)
    if len(ss) > MAX_SETS:
        raise Refused(f"{len(ss)} sets in the registry, at most {MAX_SETS} are allowed")
    cur = ss[-1]
    if result_of(cur):
        raise Refused(f"set {cur['set']} is already decided; its result is final")
    runs = preparation_runs(cur["lines"])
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
        raise Refused("a given trial list belongs to no registered preparation run of this set")
    solves, repeats, crashes, systems = [], [], {"of_our_own": 0, "outside": 0, "unproven": 0}, []
    for x in runs:
        d = by_sha[x["registered_list_sha256"]]
        cfg, man = d.get("config") or {}, _manifest(x)
        if cfg.get("interruption_rule") != IN.RULE:
            raise Refused(f"{x.get('folder')}: the list does not carry the interruption rule")
        s, c = _solves(d, x, reg_path, Path(base), lines, verdict_kw)
        for q in crashes:
            crashes[q] += c[q]
        if cfg.get("pose_log") is not True:
            repeats += s
            continue
        solves += s
        systems.append({"commit": man.get("commit"), "code_of_the_runs": man.get("g6_code_sha256"), "settings": {q: cfg.get(q) for q in SETTINGS}})
    for f in ("seed", "draw_seed", "record_sha256"):
        v = [s[f] for s in solves if s[f] is not None]
        if len(set(v)) != len(v):
            raise Refused(f"the same {f} appears twice among the preparation solves")
    used = {t.get("seed") for s in ss[:-1] for r in preparation_runs(s["lines"]) for t in _manifest(r).get("trials") or []}
    if used & {s["seed"] for s in solves}:
        raise Refused(f"seed(s) already used in an earlier set: {sorted(used & {s['seed'] for s in solves})}")
    extra = sorted({s["seed"] for s in repeats} - {s["seed"] for s in solves})
    if extra:
        raise Refused(f"solve(s) without the pose log that repeat no counted solve: {extra}")
    for q in ("code_of_the_runs", "settings"):
        if any(y[q] != systems[0][q] for y in systems):
            raise Refused(f"the runs of the set differ in {q}: seven solves on one code with one set of settings are needed")
    have = {st: sum(1 for s in solves if s["record"] and s["length"] == st) for st in {*NEED, *(s["length"] for s in solves)}}
    if any(have.get(st, 0) < n for st, n in NEED.items()):
        raise Refused(f"not yet: records by length {have}, needed {NEED}; a solve without a record is replaced by another one")
    if have != {**dict.fromkeys(have, 0), **NEED}:
        raise Refused(f"more records than planned: {have}, planned {NEED}; none can be added to improve the count")
    d = RULE.decide(solves)
    n = d["operations"]
    before = [earlier_set(s, ss[i + 1]["opened"]) for i, s in enumerate(ss[:-1])]
    return {"schema": SCHEMA, "earlier_sets": before, "set": cur["set"], "crashes": crashes,
            "crash_statement": f"Crashes in all preparation runs of set {cur['set']}: {crashes['of_our_own']} of our own, {crashes['outside']} from "
                               f"outside, {crashes['unproven']} unproven.",
            "decision": "go" if d["go"] else "stop", "operations": n, "failures": d["failures"],
            "allowed_failures": RULE.allowed_failures(n) if n else None, "min_operations": RULE.MIN_OPS, "reasons": d["reasons"],
            "solves_begun": len(solves), "solves_without_record": d["without_record"], "solves": solves, "repeats_not_counted": repeats,
            "system": {"commits": sorted({str(y["commit"]) for y in systems}), "code_of_the_runs": systems[0]["code_of_the_runs"],
                       "code_compared": code_now(), "switches_not_compared": {k: list(v) for k, v in SWITCHES.items()},
                       "settings": systems[0]["settings"], "hold": HOLD},
            "registry_sha256_before": _sha(reg_path.read_bytes())}


def write(result: dict, reg_path: Path, time: str) -> tuple[Path, str]:
    """The result beside the registry (never overwritten) and its SHA-256 in the registry. If the program died between the two, the file is there
    without a registry line: the same result completes it (review V2), another one is refused."""
    import g6_integrity as GI
    path = Path(reg_path).with_name(f"g6_go_result_set{result['set']}.json")
    data = json.dumps(result, indent=1, sort_keys=True).encode()
    if path.exists():
        if path.read_bytes() != data:
            raise Refused(f"{path.name} exists with another content; it is not overwritten")
    else:
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)                         # whole or not at all
    GI._append_registry(Path(reg_path), {"seq": len(GI.read_registry(Path(reg_path))) + 1, "kind": KIND, "set": result["set"], "time": time,
                                         "file": path.name, "result_sha256": _sha(data), "decision": result["decision"],
                                         "operations": result["operations"], "failures": result["failures"]})
    return path, _sha(data)


# ---- the scored start --------------------------------------------------------------------------------------------------------------
def start_problems(doc: dict, reg_path: Path) -> list[str]:
    """Scored lists under the interruption rule only. Checked before a start and again by the verdict."""
    if not IN.required(doc) or doc.get("mode") != "scored":
        return []
    import g6_integrity as GI
    reg_path, cfg = Path(reg_path), doc.get("config") or {}
    want, p = cfg.get("go_result_sha256"), [f"go rule: {x}" for x in not_of_record(reg_path)]
    if not want:
        return p + ["go rule: the registered list names no result (config.go_result_sha256); g6_go.py writes it"]
    ss = sets(GI.read_registry(reg_path))
    line = result_of(ss[-1])
    if line is None or line.get("result_sha256") != want or sum(1 for x in ss[-1]["lines"] if x.get("kind") == KIND) != 1:
        return p + [f"go rule: the result named by the list is not the one of the last preparation set (set {ss[-1]['set']})"]
    try:
        data = reg_path.with_name(str(line.get("file"))).read_bytes()
        r = json.loads(data)
        system = r["system"]
    except (OSError, ValueError, KeyError) as e:
        return p + [f"go rule: result file missing or unreadable ({type(e).__name__})"]
    if _sha(data) != want:
        p.append("go rule: the result file was altered")
    i = ss[-1]["lines"].index(line)
    logged = {x.get("record_sha256") for x in ss[-1]["lines"][:i] if x.get("kind") == "run_record"}
    if any(s["record"] and s["record_sha256"] not in logged for s in r.get("solves", [])):
        p.append("go rule: a record behind the result is not in the attempt registry")
    trials = doc.get("trials") or []
    if r.get("decision") != "go" and not all(is_short_registered(t) for t in trials):
        p.append(f"go rule: the decision is {r.get('decision')!r}: no long registered solves under this plan (a solve is short only if its draw, "
                 f"scramble and solution have at most {SHORT_LENGTH} turns)")
    now = code_now()
    diff = sorted(f for f in {*now, *system["code_compared"]} if now.get(f) != system["code_compared"].get(f))
    if diff:
        p.append(f"go rule: the code is not the one of the preparation solves: {diff}")
    other = sorted(q for q in SETTINGS if cfg.get(q) != system["settings"].get(q))
    if other:
        p.append(f"go rule: the settings differ from those of the preparation solves: {other}")
    if any(t.get("hold") != system["hold"] for t in trials):
        p.append(f"go rule: a registered solve does not use the hold {system['hold']!r} of the preparation solves")
    after = [x["attempt_id"] for x in preparation_runs(ss[-1]["lines"][i + 1:])]
    if sorted(after) != sorted(cfg.get("runs_after_go") or []):
        c = _crashes(ss[-1]["lines"], set(after))
        p.append(f"go rule: {len(after)} preparation run(s) after the decision (crashes: {c}) are not named in the list "
                 f"(config.runs_after_go): {after}")
    return p


def print_result(r: dict) -> None:
    for s in r["earlier_sets"]:
        c = s["crashes"]
        print(f"Earlier set {s['set']}: {s['ended_as']}. Crashes: {c['of_our_own']} of our own, {c['outside']} from outside, {c['unproven']} unproven. "
              f"{s['records']} records, {s['solved']} solved, {s['failed_operations']} of {s['operations']} operations failed.")
        print(f"  Ended by a repair: {s['reason']} (commits {str(s['commits'][0])[:12]} to {str(s['commits'][1])[:12]}: "
              f"{', '.join(s['files_changed'] or [])})")
    print(r["crash_statement"])
    print(f"Set {r['set']}. Solves begun: {r['solves_begun']}, without a record: {r['solves_without_record']}. Operations: {r['operations']} (at least "
          f"{r['min_operations']}). Failures: {r['failures']} (at most {r['allowed_failures']}).")
    for x in r["reasons"]:
        print(f"  - {x}")
    print(f"Decision: {r['decision']}")


def main(argv=None) -> int:
    import g6_exec as X
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--trials", type=Path, nargs="+", help="the trial lists of ALL preparation runs of the current set")
    ap.add_argument("--new-set", action="store_true", help="end the current set after a repair of the code and start the second one")
    ap.add_argument("--reason", help="with --new-set: what was repaired, in a sentence")
    a = ap.parse_args(argv)
    reg = registry_of_record()                        # no option: there is one registry
    try:
        if bool(a.trials) is a.new_set:
            raise Refused("give either --trials or --new-set")
        probs = history_problems(reg, X.R4._git, committed=True)
        if probs:
            raise Refused("; ".join(probs))
        if a.new_set:
            x = new_set(reg, a.reason, X.R4._now(), X.R4._git)
            print(f"Set {x['set']} started. The set before it: {x['ends_set']}. Changed: {', '.join(x['files_changed'])}. Commit the registry.")
            return 0
        r = evaluate([json.loads(p.read_text(encoding="utf-8")) for p in a.trials], reg, X.REPO)
        path, sha = write(r, reg, X.R4._now())
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED, no decision: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print_result(r)
    print(f"Result: {path}, SHA-256 {sha}. Commit it together with the registry.")
    return 0 if r["decision"] == "go" else 1


if __name__ == "__main__":
    sys.exit(main())
