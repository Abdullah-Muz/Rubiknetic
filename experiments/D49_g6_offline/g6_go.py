"""Applies the go rule (``g6_go_rule``; draft v3.1 §5.3) to the records of the preparation solves (UNSCORED; PROPOSAL; NOT IN FORCE).

  g6_go.py --announce LIST.json [--machine-check]    BEFORE a run: writes its list into the registry; then commit and push
  g6_go.py --withdraw LIST.json --reason "..."       an announced list is not started in this form; its solves still have to be run
  g6_go.py --trials LIST1.json LIST2.json ...        decide on the current set
  g6_go.py --new-set --defect "..." --record TID --function NAME      another set; needs a row of the user
  g6_go.py --new-set --camera                        the final camera code gets its own set

ORDER OF WORK. All planned code (``PLANNED``), then the machine checks, then ``RESUME_ENABLED``, the reviewer's check, the preparation solves on that
code, the go rule, the freeze. A machine check is announced as one, before the first preparation list. It is not evidence: it is shown, never
counted, and its seeds and scrambles are never used again. The switches of the freeze (``SWITCHES``) and comments are not a change of the code.

ONE REGISTRY, SEEN FROM OUTSIDE. Only the repository's attempt registry (``registry_of_record``) counts. Every run is announced in it before it
starts, and every start needs the whole registry committed AND pushed (``history_problems``): the push is the outside record. Every entry
that was ever committed must still be there, in its place. Only a line that is no entry (a merge mark, a torn line) may go; the report shows it.

NOTHING ANNOUNCED IS LEFT OUT. Every announced preparation solve must be begun with its own seeds, solution and plan, also after a withdrawal. Until then each
missing one counts as a failure and there is no decision. Only a row of the user excuses a list ("not running list ...").

SETS. A set is seven preparation solves on one code: an announcement on other code is refused. Every further set needs a row of the user, whatever
ended the one before (repair, "stop", abandoned). A repair names the defect, the record that showed it and the changed function; a comment is
not a change. The set for the final camera code needs no row: possible once, after a "go", with a "go" of its own. Earlier sets are shown first.
THE USER'S ROW (``decision_row``) is the user's own explicit yes, in fixed words. The standing approval (P-214) does not count.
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
# Planned changes of the code (draft v3.1 §10). Set to True in the commit that builds AND tests the change; the reviewer checks it.
PLANNED = {
    "count of passes on first attempts (k1) beside k": True,
    "passes over started trials beside k of N": True,
    "stop of stage R after 10 failures": True,
    "corrected wording: the executor never receives X (recolour.py)": True,
    "camera route: pause, reading, second plan, record bound to its reading, guarded separate process for reader and planner": False,      # waits for G5
    "g6_compile.py, s1_compile.sh, run_logged.sh on the pinned list (v2 §10 item 7)": True,
    "G4 scope words and signed-off thresholds in every verdict (v2 §10 item 9)": False,       # waits for G4's outcome
    "status of the registered seeds in seed_audit.py": True,
    "time limit inside a solve: decided, and built if wanted (G-32)": False,        # waits for the user: G6_TWO_DECISIONS_G32_G9.md
    "retry budget per solve: decided, and built if changed (G-9)": False,        # waits for the user: the same file
}
USER_YES = "explicit yes of the user to {}, not under P-214"  # in the row; its last cell: APPROVED (USER DECISION yyyy-mm-dd)
ANNOUNCE, WITHDRAW = "go_announced", "go_withdrawn"
KIND, SET_KIND, SCHEMA = "go_result", "go_set", "g6-go-result-v3"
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
    """Read-only git for the repository: git, or git.exe if this folder was made by Windows git. Written here because D49 never imports D53."""
    import shutil
    import subprocess

    import g6_integrity as GI

    def runner(exe, root):
        def run(*args):
            r = subprocess.run([exe, "--no-optional-locks", "-c", "safe.directory=*", "-C", str(root), *args], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(f"git {' '.join(args[:3])}: exit {r.returncode}: {r.stderr.strip()[:300]}")
            return r.stdout
        return run
    git = runner("git", GI.REPO)
    try:
        git("rev-parse", "--verify", "HEAD")
    except RuntimeError:
        if not (shutil.which("git.exe") and shutil.which("wslpath")):
            raise
        git = runner("git.exe", subprocess.run(["wslpath", "-w", str(GI.REPO)], capture_output=True, text=True).stdout.strip())
        git("rev-parse", "--verify", "HEAD")
    return git


def history_problems(reg_path: Path, git, pushed: bool = True, damaged: list | None = None) -> list[str]:
    """The present registry is the committed one, holds every entry of every committed version of it (any branch), and with ``pushed`` the same
    version is on the server now (asked with ``git ls-remote``). ``git``: read-only callable returning text. ``damaged`` collects committed
    lines that are no entries: they are not needed, and shown in the report."""
    reg_path = Path(reg_path)
    now = reg_path.read_text(encoding="utf-8") if reg_path.exists() else ""
    try:
        top = Path(git("rev-parse", "--show-toplevel").strip())
        try:
            rel = reg_path.resolve().relative_to(top.resolve()).as_posix()
        except ValueError:                            # git.exe names a Windows path
            import g6_integrity as GI
            rel = reg_path.resolve().relative_to(Path(GI.REPO).resolve()).as_posix()

        def at(rev):
            return git("show", f"{rev}:{rel}").rstrip("\n") if git("ls-tree", "--name-only", rev, "--", rel).strip() else ""
        p = []
        for c in git("log", "--all", "--format=%H", "--", rel).split():
            torn = _torn_lines(at(c), now)
            if torn is None:
                p.append(f"attempt registry: its version in commit {c[:12]} is not the beginning of the present file (entries were removed or changed)")
            elif torn and damaged is not None:
                damaged += [f"commit {c[:12]}: {x[:80]}" for x in torn]
        if at("HEAD") != now.rstrip("\n"):
            p.append("attempt registry: it has entries that are not committed; commit and push it before anything starts")
        elif pushed and now:
            branch = git("rev-parse", "--abbrev-ref", "HEAD").strip()
            remote = git("ls-remote", "origin", f"refs/heads/{branch}").split()
            try:
                there = at(remote[0]) if remote else ""
            except Exception:  # noqa: BLE001  (the commit is not here)
                return p + [f"attempt registry: its history cannot be read: the server's branch {branch} has commits that are missing here. "
                            "Run 'git pull --ff-only', then repeat"]
            if there != now.rstrip("\n"):
                p.append(f"attempt registry: the server's branch {branch} does not hold the present entries; push before anything starts")
        return p
    except Exception as e:  # noqa: BLE001  (git or the server not readable: refuse rather than assume)
        return [f"attempt registry: its history cannot be read ({type(e).__name__}: {e})"]


def _torn_lines(old: str, now: str) -> list[str] | None:
    """The lines of a committed version that are no entries and are gone now; None if an entry is missing, changed or moved. After such a line,
    and only there, the present file may hold entries that the committed version lacks (the ones the damage hid)."""
    have, i, torn, gap = now.splitlines(), 0, [], False
    for x in old.splitlines():
        j = next((k for k in range(i, len(have)) if have[k] == x), None) if gap else i if i < len(have) and have[i] == x else None
        if j is not None:
            i, gap = j + 1, False
            continue
        try:
            if isinstance(json.loads(x), dict):
                return None
        except ValueError:
            pass
        torn, gap = torn + [x], True
    return torn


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
    """Declared runs that are neither scored, nor a reproducibility re-run, nor a machine check."""
    checks = {x["list_sha256"] for x in lines if x.get("kind") == ANNOUNCE and x.get("machine_check")}
    return [x for x in lines if x.get("registered_list_sha256") not in checks and "registered_list_sha256" in x and x.get("mode") == "smoke" and not x.get("r10_log")
            and x.get("kind") != "rerun_reattempt"]


SAME = ("seed", "draw_seed", "solution", "plan_sha256")     # the same solve: same seeds, same solution, same plan (review R1)


def _key(s: dict) -> tuple:
    return tuple(s.get(f) for f in SAME)


def _scramble(t: dict) -> str:
    """The scrambled cube itself, whatever the seed (review R2)."""
    x = t.get("scramble")
    return _sha(json.dumps(x.get("cubie", x) if isinstance(x, dict) else x, sort_keys=True).encode())


def announced(lines: list[dict], solves: list[dict]) -> list[dict]:
    """Every announcement in ``lines``: what became of it and of each of its solves. ``solves``: the begun ones that were read."""
    begun, ran = {_key(s): s for s in solves}, {x.get("registered_list_sha256") for x in lines}
    out = []
    for i, x in enumerate(lines):
        if x.get("kind") != ANNOUNCE:
            continue
        later = next((y for y in lines[i + 1:] if y.get("kind") in (ANNOUNCE, WITHDRAW) and y.get("list_sha256") == x["list_sha256"]), {})
        a = {"list_sha256": x["list_sha256"], "mode": x.get("mode"), "machine_check": x.get("machine_check") is True, "solves": [],
             "withdrawn": later.get("reason"), "excused_by_row": later.get("decision_row"), "line": i}
        for _exp, tid, *key, _scr in x["solves"]:
            s = begun.get(tuple(key))
            a["solves"].append({"tid": tid, **dict(zip(SAME, key)), "begun": s is not None, "what": (
                f"{'solved' if s['solved'] else 'not solved'}, {s['failed_ops']} of {s['ops']} operations failed" if s["record"] else "begun, no record")
                if s else "in a started run, not read" if x["list_sha256"] in ran and not a["withdrawn"] else "never run"})
        out.append(a)
    return out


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


def earlier_set(s: dict, then: dict, base: Path = HERE.parents[1]) -> dict:
    """The report of a closed set, from the registry and its records (each checked against its logged SHA-256, scored with today's code).
    ``then``: the line that opened the next set. ``base``: root of the trial lists' plan paths."""
    import g6_verdict as V
    runs = preparation_runs(s["lines"])
    r, ids, solves, unread = result_of(s), {x["attempt_id"] for x in runs}, [], []
    for run in runs:
        whole = _manifest(run)
        man = {(t.get("exp"), t.get("tid")): t for t in whole.get("trials") or []}
        for x in s["lines"]:
            if x.get("kind") != "run_record" or x.get("of_attempt") != run["attempt_id"]:
                continue
            k = (x.get("exp"), x.get("tid"))
            try:
                data = (Path(run["folder"]) / str(k[0]) / f"{k[1]}.json").read_bytes()
                if _sha(data) != x.get("record_sha256"):
                    raise ValueError("altered")
                rec = json.loads(data)
                j = V.with_angles(run["folder"], whole, man[k], rec, base)
                if j.unreadable:
                    raise OSError(j.unreadable)       # not counted as failed: listed as not readable
                e = V.evaluate_solve(rec, j)
                solves.append({"tid": k[1], **dict(zip(SAME, _key(man[k]))), "record": True, "solved": bool(e["pass"]), "ops": sum(y["exposed"] for y in e["exposures"].values()),
                               "failed_ops": sum(y["failed"] for y in e["exposures"].values())})
            except (OSError, ValueError, KeyError, TypeError) as err:
                unread.append(f"{k[1]}: {type(err).__name__}")
    return {"set": s["set"], "ended_as": f"decided: {r['decision']}" if r else "abandoned", "reason": then.get("reason"),
            "announced": announced(s["lines"], solves), "repair": then.get("repair"), "decision_row": then.get("decision_row"), "for_the_camera_code": then.get("camera") is True,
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


def code_hash() -> str:
    """One hash over what every file of ``solve_files`` does: one set, one code. Comments and the freeze switches do not count."""
    return _sha(json.dumps(code_now(), sort_keys=True).encode())


def exact_code() -> str:
    """One hash over the exact bytes of the same files; kept in the announcement for the report only."""
    import g6_integrity as GI
    return _sha("".join(f"{f} {_sha((GI.REPO / f).read_bytes())}\n" for f in solve_files()).encode())


def announce(reg_path: Path, doc: dict, time: str, machine_check: bool = False) -> dict:
    """Before a run: its list, with every solve, goes into the registry. Then the registry is committed and pushed; the start asks for both."""
    import g6_integrity as GI
    reg_path = Path(reg_path)
    lines, sha = GI.read_registry(reg_path), GI.registered_list_sha256(doc)
    if _announcement(lines, sha) or any(x.get("registered_list_sha256") == sha for x in lines):
        raise Refused("this list is announced already, or was run")
    old = [x for x in lines if x.get("kind") == ANNOUNCE and x.get("mode") == "smoke"]
    checks = [x for x in old if x.get("machine_check")]
    if machine_check and (doc.get("mode") != "smoke" or len(old) > len(checks)):
        raise Refused("a machine check is possible only before the first preparation list, and never for a scored list")
    if not machine_check and any(t.get("seed") == s[2] or t.get("draw_seed") == s[3] or _scramble(t) == s[-1]
                                 for x in checks for s in x["solves"] for t in doc["trials"]):
        raise Refused("the seed, the draw or the scramble of a machine check is never used again")
    if any(_key(t)[:2] == tuple(s[2:4]) and _key(t) != tuple(s[2:-1]) for a in sets(lines)[-1]["lines"] if a in old and a not in checks and not any(
            w.get("kind") == WITHDRAW and w.get("decision_row") and w["list_sha256"] == a["list_sha256"] for w in lines)
           for s in a["solves"] for t in doc["trials"]):
        raise Refused("a solve that was announced before has another solution or plan here; it must be run as announced, or the user's row excuses the "
                      "first list (--withdraw LIST --decision P-NNN)")
    code = code_hash()
    if doc.get("mode") == "smoke":
        ss = sets(lines)
        missing = [k for k, done in PLANNED.items() if not done]
        if len(ss) == 1 and missing:
            raise Refused(f"planned changes of the code are missing: {missing}. Finish them first: a later change would void the preparation solves")
        codes = {x["code"] for x in ss[-1]["lines"] if x in old and x not in checks and _announcement(lines, x["list_sha256"])}
        if not machine_check and result_of(ss[-1]) is None and codes and codes != {code}:
            raise Refused("the code is not that of the first run of this set. If a file was changed by mistake, set it back; after a repair a new set "
                          "is needed (--new-set)")
    return GI._append_registry(reg_path, {"seq": len(lines) + 1, "kind": ANNOUNCE, "list_sha256": sha, "mode": doc.get("mode"), "time": time,
                                          "machine_check": machine_check, "code": code, "exact_code": exact_code(),
                                          "solves": [[t.get("exp"), t.get("tid"), *_key(t), _scramble(t)] for t in doc["trials"]]})


def withdraw(reg_path: Path, doc: dict, reason: str, time: str, git=None, decision: str | None = None) -> dict:
    """An announced list is not started in this form; the withdrawal is shown in the result. Its solves must still be run, in another list
    with the same seeds, unless ``decision`` names the user's row that excuses them."""
    import g6_integrity as GI
    lines, sha = GI.read_registry(Path(reg_path)), GI.registered_list_sha256(doc)
    if sha not in _open_announcements(lines):
        raise Refused("this list is not announced, already withdrawn, or was started: a started run cannot be withdrawn")
    if len((reason or "").split()) < 3:
        raise Refused("say why, in a sentence (--reason)")
    row = decision_row(git, decision, f"not running list {sha[:12]}") if decision else None
    return GI._append_registry(Path(reg_path), {"seq": len(lines) + 1, "kind": WITHDRAW, "list_sha256": sha, "reason": reason, "decision_row": row,
                                                "time": time})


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
    return [] if a["code"] == code_hash() else ["the code has changed since this list was announced"]


def decision_row(git, pid: str | None, subject, quote: str | None = None) -> str:
    """The id of the committed decision-log row by which the user says yes to ``subject`` (a number: that preparation set), or Refused. The last row
    about the subject counts, so a later "no" ends an earlier "yes". ``pid``: the row the operator names, if any."""
    subject = f"preparation set {subject}" if isinstance(subject, int) else subject
    words = USER_YES.format(subject)
    row = next((x for x in reversed(git("show", "HEAD:docs/DECISION_LOG.md").splitlines())
                if x.startswith("| P-") and f"of the user to {subject}," in x), "")
    cells = [c.strip(" *") for c in row.strip().strip("|").split("|")]
    if cells[0] and sum(x.lstrip().startswith(f"| {cells[0]} |") for x in git("show", "HEAD:docs/DECISION_LOG.md").splitlines()) != 1:
        raise Refused(f"the decision log has more than one row with the number {cells[0]}: a decision of the user needs its own number")
    ok = words in row and re.fullmatch(r"APPROVED \(USER DECISION \d{4}-\d\d-\d\d\)", cells[-1]) and pid in (None, cells[0])
    if not ok or (quote and quote not in row):
        raise Refused(f"this needs a recorded decision of the user: a committed row '| P-NNN | ... {words} ... | **APPROVED (USER DECISION yyyy-mm-dd)** |'"
                      + (f" that also contains '{quote}'" if quote else "") + f". The last row about it: {cells[0] or 'none'}")
    return cells[0]


def new_set(reg_path: Path, reason: str, time: str, git, *, repair: dict | None = None, decision: str | None = None, camera: bool = False) -> dict:
    """Opens the next set, by a row of the user (except the camera set). The code must differ in substance from that of at least one run of the set
    that ends; a set without a result may also end "without a repair" if the row says so (damaged files, wrong settings)."""
    import g6_integrity as GI
    reg_path = Path(reg_path)
    lines = GI.read_registry(reg_path)
    ss = sets(lines)
    number, last, runs = len(ss) + 1, result_of(ss[-1]), preparation_runs(ss[-1]["lines"])
    if not runs:
        raise Refused("the current set has no run yet: there is nothing to end; withdraw its announcements (--withdraw) if needed")
    if camera and (last is None or last["decision"] != "go" or any(s["camera"] for s in ss)):
        raise Refused("a camera set is possible once, and only after a 'go'; otherwise a change is a repair")
    if not camera and len((reason or "").split()) < 3:
        raise Refused("name the repair: --defect needs a sentence")
    old = [c for c in (str(_manifest(r).get("commit") or "").split("+")[0] for r in runs) if c]
    head = git("rev-parse", "HEAD").strip()
    files = [f for f in solve_files() if f.endswith(".py")]
    if git("status", "--porcelain", "--", *files).strip():
        raise Refused("the code has uncommitted changes; commit the repair first")

    def text(rev, f):
        return git("show", f"{rev}:{f}") + "\n" if git("ls-tree", "--name-only", rev, "--", f).strip() else ""
    code = {c: {f: comparable(f, text(c, f)) for f in files} for c in {*old, head}}
    diff = {c: [f for f in files if code[c][f] != code[head][f]] for c in dict.fromkeys(old)}      # every run of the set (review Y2)
    base = next((c for c in diff if diff[c]), None)
    changed = diff.get(base, [])
    if not camera:
        ids = {x["attempt_id"] for x in runs}
        records = sum(1 for x in ss[-1]["lines"] if x.get("kind") == "run_record" and x.get("of_attempt") in ids)
        quote = last["result_sha256"] if last else None
        if not last and records >= sum(NEED.values()) and all(code[c] == code[old[0]] for c in old):    # it could have been decided (review H2)
            quote = f"set {ss[-1]['set']} is complete but has no result"
        decision = decision_row(git, decision, number, quote)
    if not changed:
        try:
            if last:
                raise Refused("the set has a result")
            decision_row(git, decision, number, "without a repair")
        except Refused as e:
            raise Refused(f"the code has not changed since {(old or ['?'])[0][:12]} (comments and freeze switches do not count). A set without a result may "
                          f"end without a repair if the user's row says so ({e})") from e
    if repair is not None:
        r = {k: str(repair.get(k) or "").strip() for k in ("defect", "record", "function")}
        known = {x.get("tid") for x in ss[-1]["lines"]} | {s[1] for x in ss[-1]["lines"] if x.get("kind") == ANNOUNCE for s in x["solves"]}
        if not r["record"] or r["record"] not in known:
            raise Refused(f"--record {r['record']!r} is not a solve of the set that ends")
        if changed and not any(_function(text(base, f), r["function"]) != _function(text(head, f), r["function"]) for f in changed if r["function"]):
            raise Refused(f"--function {r['function']!r} did not change; changed files: {changed}")
        repair = r
    return GI._append_registry(reg_path, {"seq": len(lines) + 1, "kind": SET_KIND, "set": number, "camera": camera,
                                          "reason": "final camera code" if camera else reason, "repair": repair, "decision_row": decision,
                                          "time": time, "ends_set": f"decided: {last['decision']}" if last else "abandoned",
                                          "from_commit": base or (old or [None])[0], "to_commit": head, "files_changed": changed})


# ---- one solve ----------------------------------------------------------------------------------------------------------------
KIND_LENGTH = {"random_moves": "short", "uniform_state": "long"}


def length_class(t: dict, rec: dict | None = None) -> str:
    """"short", "long" or "between", from the turns: of the record's planned operations if there is one, else of the solution. A solve of a camera list
    (no solution in the list) counts by the kind of its draw, a short one only with the full scramble length of the plan. This is asked after the run, by the runner's side; nothing of it reaches reader or planner."""
    n = None
    kind = (t["draw_rule"].get("kind") if isinstance(t.get("draw_rule"), dict) else None) if "solution" in t and t["solution"] is None else None
    if kind in KIND_LENGTH:                            # camera list: by its draw, whatever solution was found (review B3); a short one needs its ten turns (F2)
        return KIND_LENGTH[kind] if kind != SHORT_KIND or t["draw_rule"].get("length") == SHORT_LENGTH else "between"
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
        s = {"run": aid, "exp": k[0], "tid": k[1], "seed": t["seed"], "draw_seed": t["draw_seed"], "solution": t.get("solution"),
             "plan_sha256": t.get("plan_sha256"), "label": V.stage_of(t), "hold": t["hold"],
             "record": "pass" in p, "record_sha256": None, "ops": 0, "failed_ops": 0, "solved": False, "not_outside": False}
        if s["record"]:
            data = (out / k[0] / f"{k[1]}.json").read_bytes()
            if logged.get(k) != _sha(data):
                raise Refused(f"{k[1]}: the record is not the one logged in the attempt registry")
            rec = json.loads(data)
            if ((rec.get("g6") or {}).get("camera") or {}).get("stand_in"):
                raise Refused(f"{k[1]}: read or planned by a stand-in of G5: a test, never a preparation solve")
            try:
                e = V.evaluate_solve(rec, X.readable(V.with_angles(out, doc, t, rec, base)))["exposures"]
            except X.Refusal as err:
                raise Refused(f"{out.name}: {err}") from err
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
def evaluate(docs: list[dict], reg_path: Path, base: Path, *, damaged: list | None = None, **verdict_kw) -> dict:
    """The result document for the current set, or Refused. Decision "open": an announced solve was not begun; nothing is written then."""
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
    told = {x["list_sha256"]: x.get("code") for x in cur["lines"] if x.get("kind") == ANNOUNCE}
    silent = [x.get("folder") for x in runs if x["registered_list_sha256"] not in told]
    if silent:
        raise Refused(f"run(s) without an announcement in this set: {silent}")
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
        # the start compared the code with the announcement; a freeze switch or a comment changed since then is no other code (review P1)
        same = {"code": man.get("g6_code_sha256")} if told[x["registered_list_sha256"]] == code_hash() else {}
        s, c = _solves(d, x, reg_path, Path(base), lines, {**same, **verdict_kw})
        for q in crashes:
            crashes[q] += c[q]
        if cfg.get("pose_log") is not True:
            repeats += s
            continue
        solves += s
        systems.append({"commit": man.get("commit"), "code_of_the_runs": man.get("g6_code_sha256"), "code": told[x["registered_list_sha256"]], "settings": {q: cfg.get(q) for q in SETTINGS}, "start_source": d.get("start_source"),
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
    for q in ("code", "settings", "artifacts", "start_source"):
        if any(y[q] != systems[0][q] for y in systems):
            raise Refused(f"the runs of the set differ in {q}: seven solves on one code with one set of settings are needed")
    fate = announced(cur["lines"], solves + repeats)
    rec = [i for i, x in enumerate(cur["lines"]) if x.get("kind") == "run_record" and x.get("of_attempt") in {y["attempt_id"] for y in runs}]
    full = rec[sum(NEED.values()) - 1] if len(rec) >= sum(NEED.values()) else len(cur["lines"])
    late = {_key(s) for a in fate if a["withdrawn"] and a["line"] < full for s in a["solves"]}      # taken back once, run after all: one more solve
    have = {st: [s for s in solves if s["record"] and s["length"] == st] for st in {*NEED, *(s["length"] for s in solves)}}
    count = {st: len(v) for st, v in have.items()}
    if any(count[st] < n for st, n in NEED.items()):
        raise Refused(f"not yet: records by length {count}, needed {NEED}; a solve without a record is replaced by another one")
    if any(sum(_key(s) not in late for s in v) > NEED.get(st, 0) for st, v in have.items()):
        raise Refused(f"more records than planned: {count}, planned {NEED}; none can be added to improve the count")
    begun = {_key(s) for s in solves + repeats}
    missing = {_key(s): s["tid"] for a in fate if a["mode"] == "smoke" and not a["machine_check"] and not a["excused_by_row"]
               for s in a["solves"] if _key(s) not in begun}
    d = RULE.decide(solves)
    n = d["operations"]
    if missing:                                       # review H1: counted as failures until they are run
        d["failures"] += len(missing)
        d["reasons"].insert(0, f"announced and never run: {sorted(missing.values())}. Run them with their own seeds, or show the user's row (--withdraw "
                               "LIST --decision P-NNN)")
    ids = {x["attempt_id"] for x in cur["lines"] if "attempt_id" in x and x.get("registered_list_sha256") in {
        a["list_sha256"] for a in fate if a["machine_check"]}}
    before = [earlier_set(s, ss[i + 1]["opened"], Path(base)) for i, s in enumerate(ss[:-1])]
    return {"schema": SCHEMA, "earlier_sets": before, "set": cur["set"], "crashes": crashes,
            "crash_statement": f"Crashes in all preparation runs of set {cur['set']}: {crashes['of_our_own']} of our own, {crashes['outside']} from "
                               f"outside, {crashes['unproven']} unproven.",
            "chance_note": RULE.TWO_SETS_NOTE, "announced": fate, "machine_check_crashes": _crashes(cur["lines"], ids),
            "damaged_registry_lines": damaged or [], "decision": "open" if missing else "go" if d["go"] else "stop", "operations": n, "failures": d["failures"],
            "allowed_failures": RULE.allowed_failures(n) if n else None, "min_operations": RULE.MIN_OPS, "reasons": d["reasons"],
            "solves_begun": len(solves), "solves_without_record": d["without_record"], "solves": solves, "repeats_not_counted": repeats,
            "system": {"commits": sorted({str(y["commit"]) for y in systems}), "code_of_the_runs": systems[0]["code_of_the_runs"],
                       "exact_codes": sorted({str(x.get("exact_code")) for x in cur["lines"] if x.get("kind") == ANNOUNCE and x["list_sha256"] in shas}),
                       "code_compared": code_now(), "switches_not_compared": {k: list(v) for k, v in SWITCHES.items()},
                       "settings": systems[0]["settings"], "start_source": systems[0]["start_source"], "artifacts": systems[0]["artifacts"], "hold": HOLD},
            "registry_sha256_before": _sha(reg_path.read_bytes())}


def write(result: dict, reg_path: Path, time: str) -> tuple[Path, str]:
    """The result beside the registry (never overwritten) and its SHA-256 in the registry. If the program died between the two, the file is there
    without a registry line: the same result completes it (review V2), another one is refused."""
    import g6_integrity as GI
    if result["decision"] == "open":
        raise Refused("no decision yet: " + result["reasons"][0])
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
    if doc.get("start_source") != system.get("start_source"):
        p.append(f"go rule: the preparation solves used the route {system.get('start_source') or 'paper'!r}, this list {doc.get('start_source') or 'paper'!r}: what is counted "
                 "must have been practised (choice N, P-214)")
    if any(t.get("hold") != system["hold"] for t in trials):
        p.append(f"go rule: a registered solve does not use the hold {system['hold']!r} of the preparation solves")
    after = [x["attempt_id"] for x in preparation_runs(ss[-1]["lines"][i + 1:])]
    if sorted(after) != sorted(cfg.get("runs_after_go") or []):
        c = _crashes(ss[-1]["lines"], set(after))
        p.append(f"go rule: {len(after)} preparation run(s) after the decision (crashes: {c}) are not named in the list "
                 f"(config.runs_after_go): {after}")
    return p


def _print_announced(rows: list[dict]) -> None:
    for a in rows:
        print(f"  {'Machine check, not counted' if a['machine_check'] else 'Announced'}: list {a['list_sha256'][:12]}: "
              + "; ".join(f"{s['tid']}: {s['what']}" for s in a["solves"])
              + (f". WITHDRAWN: {a['withdrawn']} (user's row: {a['excused_by_row'] or 'none'})" if a["withdrawn"] else ""))


def print_result(r: dict) -> None:
    for s in r["earlier_sets"]:
        c = s["crashes"]
        print(f"Earlier set {s['set']}: {s['ended_as']}. Crashes: {c['of_our_own']} of our own, {c['outside']} from outside, {c['unproven']} unproven. "
              f"{s['records']} records, {s['solved']} solved, {s['failed_operations']} of {s['operations']} operations failed.")
        print(f"  Next set because of {'the camera code' if s['for_the_camera_code'] else 'a repair'}: {s['reason']} (commits {str(s['commits'][0])[:12]} to {str(s['commits'][1])[:12]}: "
              f"{', '.join(s['files_changed'] or [])})")
        _print_announced(s["announced"])
        if s["repair"]:
            print(f"  Defect: {s['repair']['defect']}. Shown by record {s['repair']['record']}. Changed function: {s['repair']['function']}. "
                  f"Decision of the user: {s['decision_row'] or 'camera set, not needed'}")
    print(r["crash_statement"])
    print(f"Set {r['set']}. Solves begun: {r['solves_begun']}, without a record: {r['solves_without_record']}. Operations: {r['operations']} (at least "
          f"{r['min_operations']}). Failures: {r['failures']} (at most {r['allowed_failures']}).")
    _print_announced(r["announced"])
    if any(r["machine_check_crashes"].values()):
        print(f"  Crashes in machine checks: {r['machine_check_crashes']}")
    for x in r["damaged_registry_lines"]:
        print(f"  Damaged registry line, no entry: {x}")
    for x in r["reasons"]:
        print(f"  - {x}")
    print(r["chance_note"])
    print(f"Decision: {r['decision']}")


def main(argv=None) -> int:
    import g6_exec as X
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--announce", type=Path, metavar="LIST", help="before a run; then commit and push the registry")
    what.add_argument("--withdraw", type=Path, metavar="LIST", help="an announced list is not started in this form (needs --reason)")
    what.add_argument("--trials", type=Path, nargs="+", metavar="LIST", help="decide: the lists of ALL preparation runs of the current set")
    what.add_argument("--new-set", action="store_true", help="after a repair (--defect --record --function), or with --camera")
    for f, h in (("--reason", "why a list is withdrawn"), ("--defect", "what was wrong, in a sentence"), ("--record", "the solve that showed it"),
                 ("--function", "the function that was changed"), ("--decision", "P-NNN: the user's row (a set: found by its words; a list: excuses its solves)")):
        ap.add_argument(f, help=h)
    ap.add_argument("--camera", action="store_true", help="with --new-set: the final camera code")
    ap.add_argument("--base", type=Path, default=None, help="with --trials: root of the lists' relative paths, as given to the runs")
    ap.add_argument("--machine-check", action="store_true", help="with --announce: a first machine run, shown and never counted")
    a = ap.parse_args(argv)
    reg = registry_of_record()                        # no option: there is one registry
    try:
        git, now = repo_git(), X.R4._now()
        damaged: list = []
        probs = history_problems(reg, git, damaged=damaged)
        if probs:
            raise Refused("; ".join(probs))
        if a.announce:
            announce(reg, json.loads(a.announce.read_text(encoding="utf-8")), now, machine_check=a.machine_check)
            print("Announced. Commit and push the registry; the start refuses before that.")
            return 0
        if a.withdraw:
            withdraw(reg, json.loads(a.withdraw.read_text(encoding="utf-8")), a.reason, now, git, a.decision)
            print("Withdrawn. Its solves still have to be run unless the user's row excuses them. Commit and push the registry.")
            return 0
        if a.new_set:
            repair = None if a.camera else {"defect": a.defect, "record": a.record, "function": a.function}
            x = new_set(reg, a.defect, now, git, repair=repair, decision=a.decision, camera=a.camera)
            print(f"Set {x['set']} started. The set before it: {x['ends_set']}. Changed: {', '.join(x['files_changed'])}. Commit and push the registry.")
            return 0
        r = evaluate([json.loads(p.read_text(encoding="utf-8")) for p in a.trials], reg, a.base or X.REPO, damaged=damaged)
        if r["decision"] == "open":
            print_result(r)
            raise Refused("no decision yet; nothing was written")
        path, sha = write(r, reg, now)
    except (Refused, OSError, ValueError, KeyError, RuntimeError) as e:
        print(f"REFUSED: {type(e).__name__}: {e}\nWays out: experiments/D49_g6_offline/README.md, last table", file=sys.stderr)
        return 2
    print_result(r)
    print(f"Result: {path}, SHA-256 {sha}. Commit and push it together with the registry.")
    return 0 if r["decision"] == "go" else 1


if __name__ == "__main__":
    sys.exit(main())
