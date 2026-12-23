"""Applies the go rule (``g6_go_rule``; draft v3.1 §5.3) to the records of the preparation solves (UNSCORED; PROPOSAL; NOT IN FORCE).

  g6_go.py --announce LIST.json                      BEFORE a run: writes its list into the registry; then commit and push
  g6_go.py --withdraw LIST.json --reason "..."       an announced list is not run after all
  g6_go.py --trials LIST1.json LIST2.json ...        decide on the current set
  g6_go.py --new-set --defect "..." --record TID --function NAME [--decision P-NNN]     after a repair of the code
  g6_go.py --new-set --camera                        the final camera code gets its own set

ORDER OF WORK. All planned code first (``PLANNED``), then the preparation solves on that final code, then the go rule. The first set is refused
while a planned change is missing.

ONE REGISTRY, SEEN FROM OUTSIDE. Only the repository's attempt registry (``registry_of_record``) counts. Every run is announced in it before it
starts, and every start needs the whole registry committed AND pushed (``history_problems``): the push is the outside record. Every
committed version must be a beginning of the present file, so nothing can be removed afterwards.

SETS. A set is seven preparation solves on one code: an announcement on other code is refused. A repair ends the set, decided or not, and starts
a new one with new seeds. The repair names the defect, the record that showed it and the changed function; a comment is not a change.
After a "stop", and for any set beyond ``MAX_SETS``, a recorded decision of the user is needed. The set for the final camera code does not count
as a repair; it is possible once, after a "go", and needs a "go" of its own. The report shows the earlier sets first.
CHANCE. ``TWO_SETS_NOTE`` in ``g6_go_rule`` is part of every result.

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

A SCORED START (``start_problems``) needs the result of the last set, named by its SHA-256 in the registered list, the same settings and hold, and the
same content of every file that runs in a solve: the G6 code (apart from comments and the ``SWITCHES`` of the freeze), the frozen
controller, and the robot and magnet files. Every solve that is not short needs "go". Preparation runs after the decision must be named in the
list (``runs_after_go``).

Limits: as ``g6_interruptions``; and solves that never went through the G6 runner cannot be seen.
"""
from __future__ import annotations

import argparse
import ast
import functools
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
MAX_SETS = 2                                            # without the camera set
# Planned changes of the code (draft v3.1 §10). Set to True in the commit that builds AND tests the change; the reviewer checks it.
PLANNED = {
    "count of passes on first attempts (k1) beside k": False,
    "passes over started trials beside k of N": False,
    "stop of stage R after 10 failures": False,
    "corrected wording: the executor never receives X (recolour.py)": False,
    "camera route: pause, reading, second plan, record bound to its reading": False,
}
ANNOUNCE, WITHDRAW = "go_announced", "go_withdrawn"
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


def repo_git():
    """git for the repository (git.exe for a Windows worktree), as the start path uses it."""
    import g6_integrity as GI
    sys.path.insert(0, str(GI.REPO / "experiments" / "D53_g6_s1_tools"))
    import d53_common
    return d53_common.auto_git(GI.REPO)[0]


def history_problems(reg_path: Path, git, pushed: bool = True) -> list[str]:
    """The present registry is the committed one, every committed version of it (any branch) is its beginning, and with ``pushed`` the same
    version is on the server now (asked with ``git ls-remote``). ``git``: read-only callable returning text."""
    reg_path = Path(reg_path)
    now = reg_path.read_text(encoding="utf-8") if reg_path.exists() else ""
    try:
        top = Path(git("rev-parse", "--show-toplevel").strip())
        try:
            rel = reg_path.resolve().relative_to(top.resolve()).as_posix()
        except ValueError:                            # git.exe names a Windows path
            import g6_integrity as GI
            rel = reg_path.resolve().relative_to(Path(GI.REPO).resolve()).as_posix()
        commits = git("log", "--all", "--format=%H", "--", rel).split()
        p = [f"attempt registry: its version in commit {c[:12]} is not the beginning of the present file (entries were removed or changed)"
             for c in commits if not _holds(git, c, rel, now)]

        def at(rev):
            return git("show", f"{rev}:{rel}").rstrip("\n") if git("ls-tree", "--name-only", rev, "--", rel).strip() else ""
        if at("HEAD") != now.rstrip("\n"):
            p.append("attempt registry: it has entries that are not committed; commit and push it before anything starts")
        elif pushed and now:
            branch = git("rev-parse", "--abbrev-ref", "HEAD").strip()
            remote = git("ls-remote", "origin", f"refs/heads/{branch}").split()
            if not remote or at(remote[0]) != now.rstrip("\n"):
                p.append(f"attempt registry: the server's branch {branch} does not hold the present entries; push before anything starts")
        return p
    except Exception as e:  # noqa: BLE001  (git or the server not readable: refuse rather than assume)
        return [f"attempt registry: its history cannot be read ({type(e).__name__}: {e})"]


def _holds(git, commit: str, rel: str, now: str) -> bool:
    if not git("ls-tree", "--name-only", commit, "--", rel).strip():
        return False                                  # the file was deleted in that commit
    old = git("show", f"{commit}:{rel}").rstrip("\n")
    return now == old or now.startswith(old + "\n") or not old


# ---- sets --------------------------------------------------------------------------------------------------------------------
def sets(lines: list[dict]) -> list[dict]:
    """[{"set": number, "opened": go_set line or None, "camera": bool, "lines": registry lines of the set}]"""
    out = [{"set": 1, "opened": None, "camera": False, "lines": []}]
    for x in lines:
        if x.get("kind") == SET_KIND:
            out.append({"set": len(out) + 1, "opened": x, "camera": x.get("camera") is True, "lines": []})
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
            "announced_not_run": _open_announcements(s["lines"]), "repair": then.get("repair"), "decision_row": then.get("decision_row"), "for_the_camera_code": then.get("camera") is True,
            "commits": [then.get("from_commit"), then.get("to_commit")], "files_changed": then.get("files_changed"),
            "runs": [x.get("folder") for x in runs], "crashes": _crashes(s["lines"], ids), "records": len(solves) + len(unread),
            "solved": sum(x["solved"] for x in solves), "operations": sum(x["ops"] for x in solves),
            "failed_operations": sum(x["failed_ops"] for x in solves), "records_not_readable": unread,
            "result_sha256": r.get("result_sha256") if r else None}


@functools.lru_cache(maxsize=None)
def comparable(name: str, text: str) -> str:
    """SHA-256 of what a Python file does: its syntax tree without comments, docstrings and the freeze switches. Other files: their text."""
    text = text.replace("\r\n", "\n")
    if not str(name).endswith(".py"):
        return _sha(text.encode())
    tree, off = ast.parse(text), SWITCHES.get(Path(name).name, ())
    tree.body = [n for n in tree.body if not any(isinstance(t, ast.Name) and t.id in off for t in (
        n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AnnAssign) else []))]
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(
                n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:]
    return _sha(ast.dump(tree).encode())


def _function(text: str, name: str) -> str | None:
    """The syntax tree of the function, class or module constant ``name``, or None."""
    tree = ast.parse(text)
    hit = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name]
    hit += [n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    return "".join(ast.dump(n) for n in hit) or None


def solve_files() -> list[str]:
    """Every program file that can run in a solve: the pinned G6 code and the frozen G4 files (the controller), without tests."""
    import g6_integrity as GI
    out = set(GI.pinned_code_files(GI.REPO))
    for f in GI.I.runner_frozen_paths():
        p = GI.REPO / f
        for q in p.rglob("*.py") if p.is_dir() else [p]:
            if q.suffix == ".py" and q.is_file() and not f.startswith("tests/") and "__pycache__" not in q.parts:
                out.add(q.relative_to(GI.REPO).as_posix())
    return sorted(out)


def code_now() -> dict:
    import g6_integrity as GI
    return {f: comparable(f, (GI.REPO / f).read_text(encoding="utf-8")) for f in solve_files()}


def exact_code() -> str:
    """One hash over the exact bytes of every file of ``solve_files``: one set, one code."""
    import g6_integrity as GI
    return _sha("".join(f"{f} {_sha((GI.REPO / f).read_bytes())}\n" for f in solve_files()).encode())


def announce(reg_path: Path, doc: dict, time: str) -> dict:
    """Before a run: its list, with every solve, goes into the registry. Then the registry is committed and pushed; the start asks for both."""
    import g6_integrity as GI
    reg_path = Path(reg_path)
    lines, sha = GI.read_registry(reg_path), GI.registered_list_sha256(doc)
    if _announcement(lines, sha) or any(x.get("registered_list_sha256") == sha for x in lines):
        raise Refused("this list is announced already, or was run")
    if doc.get("mode") == "smoke":
        ss = sets(lines)
        missing = [k for k, done in PLANNED.items() if not done]
        if len(ss) == 1 and missing:
            raise Refused(f"planned changes of the code are missing: {missing}. Finish them first: a later change would void the preparation solves")
        codes = {x["code"] for x in ss[-1]["lines"] if x.get("kind") == ANNOUNCE and x.get("mode") == "smoke" and _announcement(lines, x["list_sha256"])}
        if result_of(ss[-1]) is None and codes and codes != {exact_code()}:
            raise Refused("the code is not that of the first run of this set. If a freeze switch was flipped, set it back; after a repair start a "
                          "new set (--new-set)")
    return GI._append_registry(reg_path, {"seq": len(lines) + 1, "kind": ANNOUNCE, "list_sha256": sha, "mode": doc.get("mode"), "time": time,
                                          "code": exact_code(), "solves": [[t.get("exp"), t.get("tid"), t.get("seed")] for t in doc["trials"]]})


def withdraw(reg_path: Path, doc: dict, reason: str, time: str) -> dict:
    """An announced list is not run after all; the withdrawal stays in the registry and in the result."""
    import g6_integrity as GI
    lines, sha = GI.read_registry(Path(reg_path)), GI.registered_list_sha256(doc)
    if sha not in _open_announcements(lines):
        raise Refused("this list is not announced, already withdrawn, or was started: a started run cannot be withdrawn")
    if len((reason or "").split()) < 3:
        raise Refused("say why, in a sentence (--reason)")
    return GI._append_registry(Path(reg_path), {"seq": len(lines) + 1, "kind": WITHDRAW, "list_sha256": sha, "reason": reason, "time": time})


def _announcement(lines: list[dict], sha: str) -> dict | None:
    """The announcement of a list that is in force: the last one, unless it was withdrawn."""
    x = [x for x in lines if x.get("kind") in (ANNOUNCE, WITHDRAW) and x.get("list_sha256") == sha][-1:]
    return x[0] if x and x[0]["kind"] == ANNOUNCE else None


def _open_announcements(lines: list[dict]) -> list[str]:
    """Lists announced, not withdrawn and never started."""
    run = {x.get("registered_list_sha256") for x in lines}
    told = dict.fromkeys(x["list_sha256"] for x in lines if x.get("kind") == ANNOUNCE)
    return [s for s in told if s not in run and _announcement(lines, s)]


def announced_problems(doc: dict, reg_path: Path) -> list[str]:
    """At every real start: the list was announced and not withdrawn, on exactly the present code."""
    import g6_integrity as GI
    lines, sha = GI.read_registry(Path(reg_path)), GI.registered_list_sha256(doc)
    a = _announcement(lines, sha)
    if a is None:
        return ["this list is not announced (g6_go.py --announce LIST, then commit and push)"]
    if doc.get("mode") == "smoke" and a not in sets(lines)[-1]["lines"]:
        return ["this list was announced in an earlier set: withdraw it and announce it again"]
    return [] if a["code"] == exact_code() else ["the code has changed since this list was announced"]


def decision_row(git, pid: str | None, number: int, stop_sha: str | None) -> str:
    """The committed decision-log row by which the user allows set ``number``; Refused if it is not there."""
    need = f"preparation set {number} approved"
    if not pid:
        raise Refused(f"this set needs a recorded decision of the user: a row '| P-NNN | ... {need} ...'" + (
            f" that quotes the result {stop_sha} and says why the repair explains the failures" if stop_sha else "") + ", then --decision P-NNN")
    row = next((x for x in git("show", "HEAD:docs/DECISION_LOG.md").splitlines() if x.startswith(f"| {pid} |")), "")
    if need not in row or (stop_sha and stop_sha not in row):
        raise Refused(f"the committed decision-log row {pid} does not say '{need}'" + (" or does not quote the result it follows" if stop_sha else ""))
    return pid


def new_set(reg_path: Path, reason: str, time: str, git, *, repair: dict | None = None, decision: str | None = None, camera: bool = False) -> dict:
    """Opens the next set. The code must differ in substance from that of at least one run of the set that ends. Only a set that was never
    decided may end without that (damaged files, wrong settings), and only by a recorded decision of the user."""
    import g6_integrity as GI
    reg_path = Path(reg_path)
    lines = GI.read_registry(reg_path)
    ss = sets(lines)
    last = result_of(ss[-1])
    runs = preparation_runs(ss[-1]["lines"])
    if not runs:
        raise Refused("the current set has no run yet: there is nothing to end; withdraw its announcements (--withdraw) if needed")
    if camera:
        if last is None or last["decision"] != "go" or any(s["camera"] for s in ss):
            raise Refused("a camera set is possible once, and only after a 'go'; otherwise a change is a repair")
    elif len((reason or "").split()) < 3:
        raise Refused("name the repair: --reason needs a sentence")
    stop = last["result_sha256"] if last is not None and last["decision"] == "stop" else None
    if decision or (not camera and (stop or sum(not s["camera"] for s in ss) >= MAX_SETS)):
        decision = decision_row(git, decision, len(ss) + 1, stop)
    old = [str(_manifest(r).get("commit") or "").split("+")[0] for r in runs]
    head = git("rev-parse", "HEAD").strip()
    by_user = decision is not None and last is None
    if not all(old) and not by_user:
        raise Refused("the commit of a run cannot be read from its manifest; restore the file, or end the set by a decision of the user (--decision)")
    old = [c for c in old if c]
    files = [f for f in solve_files() if f.endswith(".py")]
    if git("status", "--porcelain", "--", *files).strip():
        raise Refused("the code has uncommitted changes; commit the repair first")

    def text(rev, f):
        return git("show", f"{rev}:{f}") + "\n" if git("ls-tree", "--name-only", rev, "--", f).strip() else ""
    base, changed = None, []
    for c in dict.fromkeys(old):                      # every run of the set, the earliest first (review Y2)
        changed = [f for f in files if comparable(f, text(c, f)) != comparable(f, text(head, f))]
        if changed:
            base = c
            break
    if not changed and not by_user:
        raise Refused(f"the code has not changed since {old[0][:12]} (comments and freeze switches do not count): a set is not started again "
                      "without a repair" + ("" if last else ", except by a decision of the user (--decision)"))
    if repair is not None:
        r = {k: str(repair.get(k) or "").strip() for k in ("defect", "record", "function")}
        known = {x.get("tid") for x in ss[-1]["lines"]} | {s[1] for x in ss[-1]["lines"] if x.get("kind") == ANNOUNCE for s in x["solves"]}
        if not r["record"] or r["record"] not in known:
            raise Refused(f"--record {r['record']!r} is not a solve of the set that ends")
        if changed and not any(_function(text(base, f), r["function"]) != _function(text(head, f), r["function"]) for f in changed if r["function"]):
            raise Refused(f"--function {r['function']!r} did not change; changed files: {changed}")
        repair = r
    return GI._append_registry(reg_path, {"seq": len(lines) + 1, "kind": SET_KIND, "set": len(ss) + 1, "camera": camera,
                                          "reason": "final camera code" if camera else reason, "repair": repair, "decision_row": decision,
                                          "time": time, "ends_set": f"decided: {last['decision']}" if last else "abandoned",
                                          "from_commit": base or (old or [None])[0], "to_commit": head, "files_changed": changed})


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
    cur = ss[-1]
    if result_of(cur):
        raise Refused(f"set {cur['set']} is already decided; its result is final")
    runs = preparation_runs(cur["lines"])
    told = [x["list_sha256"] for x in cur["lines"] if x.get("kind") == ANNOUNCE]
    silent = [x.get("folder") for x in runs if x["registered_list_sha256"] not in told]
    if silent:
        raise Refused(f"run(s) without an announcement in this set: {silent}")
    waiting = [s for s in _open_announcements(cur["lines"]) if any(x.get("list_sha256") == s and x.get("mode") == "smoke" for x in cur["lines"])]
    if waiting:
        raise Refused(f"announced list(s) that were never run: {waiting}. Run them, or withdraw them (--withdraw)")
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
        systems.append({"commit": man.get("commit"), "code_of_the_runs": man.get("g6_code_sha256"), "settings": {q: cfg.get(q) for q in SETTINGS},
                        "artifacts": {f: h for f, h in (man.get("artifacts") or {}).items() if f not in {t.get("plan") for t in d["trials"]}}})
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
    for q in ("code_of_the_runs", "settings", "artifacts"):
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
            "chance_note": RULE.TWO_SETS_NOTE, "withdrawn": [{"list_sha256": x["list_sha256"], "reason": x["reason"]}
                                                              for x in cur["lines"] if x.get("kind") == WITHDRAW],
            "decision": "go" if d["go"] else "stop", "operations": n, "failures": d["failures"],
            "allowed_failures": RULE.allowed_failures(n) if n else None, "min_operations": RULE.MIN_OPS, "reasons": d["reasons"],
            "solves_begun": len(solves), "solves_without_record": d["without_record"], "solves": solves, "repeats_not_counted": repeats,
            "system": {"commits": sorted({str(y["commit"]) for y in systems}), "code_of_the_runs": systems[0]["code_of_the_runs"],
                       "code_compared": code_now(), "switches_not_compared": {k: list(v) for k, v in SWITCHES.items()},
                       "settings": systems[0]["settings"], "artifacts": systems[0]["artifacts"], "hold": HOLD},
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
    have = doc.get("artifacts")                       # known at a real start and to the verdict: robot model, meshes, magnet table
    if have is not None:
        d2 = sorted(f for f, h in system["artifacts"].items() if have.get(f) != h)
        if d2:
            p.append(f"go rule: robot or magnet files are not those of the preparation solves: {d2}")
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
        print(f"  Next set because of {'the camera code' if s['for_the_camera_code'] else 'a repair'}: {s['reason']} (commits {str(s['commits'][0])[:12]} to {str(s['commits'][1])[:12]}: "
              f"{', '.join(s['files_changed'] or [])})")
        if s["announced_not_run"]:
            print(f"  Announced and never run: {len(s['announced_not_run'])} list(s)")
        if s["repair"]:
            print(f"  Defect: {s['repair']['defect']}. Shown by record {s['repair']['record']}. Changed function: {s['repair']['function']}. "
                  f"Decision of the user: {s['decision_row'] or 'not needed'}")
    print(r["crash_statement"])
    print(f"Set {r['set']}. Solves begun: {r['solves_begun']}, without a record: {r['solves_without_record']}. Operations: {r['operations']} (at least "
          f"{r['min_operations']}). Failures: {r['failures']} (at most {r['allowed_failures']}).")
    for x in r["withdrawn"]:
        print(f"  Announced and not run: {x['list_sha256'][:12]} ({x['reason']})")
    for x in r["reasons"]:
        print(f"  - {x}")
    print(r["chance_note"])
    print(f"Decision: {r['decision']}")


def main(argv=None) -> int:
    import g6_exec as X
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--announce", type=Path, metavar="LIST", help="before a run; then commit and push the registry")
    what.add_argument("--withdraw", type=Path, metavar="LIST", help="an announced list that is not run after all (needs --reason)")
    what.add_argument("--trials", type=Path, nargs="+", metavar="LIST", help="decide: the lists of ALL preparation runs of the current set")
    what.add_argument("--new-set", action="store_true", help="after a repair (--defect --record --function), or with --camera")
    for f, h in (("--reason", "why a list is withdrawn"), ("--defect", "what was wrong, in a sentence"), ("--record", "the solve that showed it"),
                 ("--function", "the function that was changed"), ("--decision", "P-NNN: the user's decision, if one is needed")):
        ap.add_argument(f, help=h)
    ap.add_argument("--camera", action="store_true", help="with --new-set: the final camera code")
    a = ap.parse_args(argv)
    reg = registry_of_record()                        # no option: there is one registry
    try:
        git, now = repo_git(), X.R4._now()
        probs = history_problems(reg, git)
        if probs:
            raise Refused("; ".join(probs))
        if a.announce:
            announce(reg, json.loads(a.announce.read_text(encoding="utf-8")), now)
            print("Announced. Commit and push the registry; the start refuses before that.")
            return 0
        if a.withdraw:
            withdraw(reg, json.loads(a.withdraw.read_text(encoding="utf-8")), a.reason, now)
            print("Withdrawn. Commit and push the registry.")
            return 0
        if a.new_set:
            repair = None if a.camera else {"defect": a.defect, "record": a.record, "function": a.function}
            x = new_set(reg, a.defect, now, git, repair=repair, decision=a.decision, camera=a.camera)
            print(f"Set {x['set']} started. The set before it: {x['ends_set']}. Changed: {', '.join(x['files_changed'])}. Commit and push the registry.")
            return 0
        r = evaluate([json.loads(p.read_text(encoding="utf-8")) for p in a.trials], reg, X.REPO)
        path, sha = write(r, reg, now)
    except (Refused, OSError, ValueError, KeyError, RuntimeError) as e:
        print(f"REFUSED: {type(e).__name__}: {e}\nWays out: experiments/D49_g6_offline/README.md, last table", file=sys.stderr)
        return 2
    print_result(r)
    print(f"Result: {path}, SHA-256 {sha}. Commit and push it together with the registry.")
    return 0 if r["decision"] == "go" else 1


if __name__ == "__main__":
    sys.exit(main())
