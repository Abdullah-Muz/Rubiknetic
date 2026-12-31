"""G-33 a: pin of the G4 freeze for G6 starts (UNSCORED; DRAFT PROPOSAL; NOT IN FORCE). D53 tool gap T-2.

``FACT`` (what this code does): a *pin* records the G4 freeze commit, the decision-log row that signed G4 off, the
G4 ``FROZEN_PATHS`` list as it stands in ``experiments/E9_scored_g4/run.py`` at that commit (parsed from the source
with ``ast``; nothing is imported or executed) and the git object id of every frozen path at that commit.
``pin_problems`` refuses (returns problems) unless, read-only through git:

  P1 the pin is well formed (schema, 40-hex commit, ``P-NNN`` decision);
  P2 the commit exists and is an ancestor of HEAD;
  P3 the frozen-path list at the commit and at HEAD both equal the pinned list (``run.py`` is itself a frozen path);
  P4 the object id of every frozen path at the commit equals the pinned one (a rewritten pin is caught);
  P5 ``git diff --name-only <commit> HEAD -- <paths>`` is empty (no committed change since the freeze);
  P6 ``git status --porcelain --untracked-files=all --ignored -- <paths>`` is empty (no uncommitted change, no stray
     file, no git-ignored file such as a sourceless ``.pyc``; review D53-L3). Entries inside a ``__pycache__`` folder
     are not counted: Python loads a cached ``__pycache__/*.pyc`` only for its existing source, never on its own;
  P7 (when the decision log text is given) the decision row exists and is a G4 SIGN-OFF row (review D53-M4): it
     is, character by character, the one agreed text (``SIGNOFF_TEXT``), quotes the full 40-hex commit as
     ``freeze commit <commit>`` (backticks allowed). A row that merely mentions G4 and a commit prefix (a pilot or
     interim row) is refused.

``import_dir_problems`` (review D53-L3, related): the G6 adapter puts the whole ``experiments/D28_g4_planner`` folder
on ``sys.path`` although only some of its files are frozen; it refuses an importable file there (``.py``, ``.pyc``,
``.pyo``, ``.so``, ``.pyd``; outside ``__pycache__``) that is untracked, ignored, uncommitted-changed or changed since
the freeze commit.

Any git error is a problem (fails closed). ``manifest_entry`` is what a G6 run records (in its manifest's
``environment`` under ``g4_freeze``, D53 ``real_start``); ``resume_problems`` compares it at every resume.

Not in force: no G4 freeze exists (G4 is not signed off, 2026-12-19); nothing here has run against a real freeze.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

SCHEMA = "d53-g4-freeze-pin-v1"
RUN_REL = "experiments/E9_scored_g4/run.py"
DECISION_LOG_REL = "docs/DECISION_LOG.md"
ENTRY_FIELDS = ("schema", "commit", "decision", "frozen_paths_sha256")
_HEX40 = re.compile(r"[0-9a-f]{40}")
# The one agreed text of each sign-off row; only number, commit and date are filled in. G4: FREEZE_COMMIT_EDITS.md section 2.10 (g4-freeze-r3, ad2f1dd7);
# G5: G6_OPEN_CHOICES_LISTS_2026-12-24.md section 4 (PROPOSAL). Nothing is searched for bad words: any other text is no sign-off (review M4).
_YES = r"\| \*\*APPROVED \(USER DECISION [0-9]{4}-[0-9]{2}-[0-9]{2}\)\*\* \|"
SIGNOFF_TEXT = {
    "G4": re.compile(r"\| (?P<pid>P-[0-9]+) \| \*\*G4 signed off; freeze commit (?P<commit>[0-9a-f]{40})\.\*\* G4 SIGNED OFF: PASS in simulation \(c1 one-layer receives "
                     r"only, narrowed after PR2\), with the limitations of the G4 report " + _YES),
    "G5": re.compile(r"\| (?P<pid>P-[0-9]+) \| \*\*G5 SIGNED OFF: PASS\*\* for the simulation, with the limits of the report " + _YES)}
SIGNOFF_RULE = ("A sign-off is taken back only by changing its own row: any change makes it differ from the agreed text, and every check then refuses it; a later row "
                "that only talks about it does not count.")
# only for a printed WARNING about later rows, never a reason to refuse (review A1: words miss some withdrawals and block honest rows)
TAKEN_BACK = re.compile(r"supersed|withdr[ae]w|revok|retract|rescind|cancel|annul|overturn|no longer|any ?more|not signed off|void|mistake|error|suspend|replac|reopen|open again", re.I)
_SIGNOFF_COMMIT = re.compile(r"freeze commit `?([0-9a-f]{7,40})`?")
IMPORTABLE_SUFFIXES = (".py", ".pyc", ".pyo", ".so", ".pyd")
_PID = re.compile(r"P-[0-9]+")


class GitError(RuntimeError):
    """A git command failed (the caller treats it as a refusal)."""


def git_runner(root, exe: str = "git"):
    """Read-only git callable ``git(*args, ok=(0,)) -> stdout`` (``--no-optional-locks``: never rewrites the index).
    Raises GitError when the exit code is not in ``ok``; returns (code, stdout) when ``ok`` is None."""
    def run(*args, ok=(0,)):
        cmd = [exe, "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(root),
               *args]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if ok is None:
            return p.returncode, p.stdout
        if p.returncode not in ok:
            raise GitError(f"git {' '.join(args[:3])}: exit {p.returncode}: {p.stderr.strip()[:300]}")
        return p.stdout
    return run


def frozen_paths_from_source(text: str) -> list[str]:
    """The literal ``FROZEN_PATHS = [...]`` of run.py's source (no import, no execution)."""
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FROZEN_PATHS"
                                                for t in node.targets):
            v = ast.literal_eval(node.value)
            if not (isinstance(v, (list, tuple)) and v and all(isinstance(x, str) for x in v)):
                raise ValueError("FROZEN_PATHS is not a non-empty list of strings")
            return list(v)
    raise ValueError(f"no FROZEN_PATHS assignment in {RUN_REL}")


def frozen_paths_at(git, rev: str) -> list[str]:
    return frozen_paths_from_source(git("show", f"{rev}:{RUN_REL}"))


def object_ids_at(git, rev: str, paths: list[str]) -> dict:
    """{path: object id} at ``rev`` (``git ls-tree``; a directory path gives its tree id). Missing paths are absent."""
    out = {}
    for line in git("ls-tree", rev, "--", *paths).splitlines():
        meta, _, name = line.partition("\t")
        parts = meta.split()
        if len(parts) == 3:
            out[name] = parts[2]
    return out


def paths_sha256(paths: list[str]) -> str:
    return hashlib.sha256(json.dumps(list(paths), separators=(",", ":")).encode("utf-8")).hexdigest()


def make_pin(git, commit: str, decision: str) -> dict:
    """The pin of ``commit`` (resolved to its full id). Raises GitError / ValueError."""
    if not _PID.fullmatch(str(decision)):
        raise ValueError(f"decision {decision!r} is not a decision-log id P-NNN")
    full = git("rev-parse", "--verify", f"{commit}^{{commit}}").strip()
    paths = frozen_paths_at(git, full)
    return {"schema": SCHEMA, "label": "G4 freeze pin for G6 starts (G-33 a; DRAFT; D53 T-2)", "commit": full,
            "decision": decision, "frozen_paths": paths, "frozen_paths_sha256": paths_sha256(paths),
            "objects": object_ids_at(git, full, paths)}


def decision_row(text: str | None, pid: str) -> str | None:
    """The first decision-log table row ``| P-NNN | ...`` (exact id), or None."""
    if not text:
        return None
    m = re.search(rf"^\| {re.escape(pid)} \|.*$", text.replace("\r", ""), re.M)
    return m.group(0) if m else None


def pin_problems(git, pin: dict, decision_log_text: str | None = None) -> list[str]:
    """P1-P7 above; empty = the G4 frozen paths at HEAD are the pinned freeze."""
    p = pin if isinstance(pin, dict) else {}
    probs = []
    if p.get("schema") != SCHEMA:
        probs.append(f"pin schema {p.get('schema')!r} != {SCHEMA!r}")
    c = p.get("commit")
    if not (isinstance(c, str) and _HEX40.fullmatch(c)):
        probs.append(f"pin commit {c!r} is not a full 40-hex commit id")
    if not (isinstance(p.get("decision"), str) and _PID.fullmatch(p["decision"])):
        probs.append(f"pin decision {p.get('decision')!r} is not P-NNN")
    paths = p.get("frozen_paths")
    if not (isinstance(paths, list) and paths and all(isinstance(x, str) for x in paths)):
        probs.append("pin frozen_paths is not a non-empty list of strings")
    elif p.get("frozen_paths_sha256") != paths_sha256(paths):
        probs.append("pin frozen_paths_sha256 does not match its frozen_paths")
    if probs:
        return ["G4 freeze pin (G-33 a): " + x for x in probs]
    try:
        rc, _ = git("cat-file", "-e", f"{c}^{{commit}}", ok=None)
        if rc != 0:
            return [f"G4 freeze pin (G-33 a): commit {c[:12]} does not exist in this repository"]
        rc, _ = git("merge-base", "--is-ancestor", c, "HEAD", ok=None)
        if rc == 1:
            probs.append(f"G4 freeze commit {c[:12]} is not an ancestor of HEAD")
        elif rc != 0:
            raise GitError(f"git merge-base --is-ancestor: exit {rc}")
        at_c, at_head = frozen_paths_at(git, c), frozen_paths_at(git, "HEAD")
        if at_c != paths:
            probs.append(f"FROZEN_PATHS in {RUN_REL} at the freeze commit differ from the pinned list")
        if at_head != paths:
            probs.append(f"FROZEN_PATHS in {RUN_REL} at HEAD differ from the pinned list")
        ids = object_ids_at(git, c, paths)
        if ids != p.get("objects"):
            bad = sorted(k for k in set(ids) | set(p.get("objects") or {}) if ids.get(k) != (p.get("objects") or {}).get(k))
            probs.append(f"pinned object ids differ from the freeze commit's: {bad[:5]}")
        diff = [x for x in git("diff", "--name-only", c, "HEAD", "--", *paths).splitlines() if x.strip()]
        if diff:
            probs.append(f"G4 frozen paths changed since the freeze commit {c[:12]}: {diff[:10]}")
        dirty = [x for x in git("status", "--porcelain", "--untracked-files=all", "--ignored", "--",
                                *paths).splitlines() if x.strip() and not _in_pycache(x)]
        if dirty:
            probs.append(f"G4 frozen paths have uncommitted changes or stray files: {dirty[:10]}")
    except (GitError, ValueError, SyntaxError, OSError) as e:
        return probs + [f"G4 freeze pin (G-33 a): cannot verify the frozen paths ({type(e).__name__}: {e}); "
                        "refusing rather than assuming they are unchanged"]
    if decision_log_text is not None:
        row = decision_row(decision_log_text, p["decision"])
        if row is None:
            probs.append(f"decision {p['decision']} is not a row of {DECISION_LOG_REL}")
        else:
            probs += signoff_problems(decision_log_text, "G4", p["decision"], c)
    return probs


def signoff_problems(text: str, gate: str = "G4", pid: str | None = None, commit: str | None = None) -> list[str]:
    """P7, and the same question for the list builder and for the start of a camera list: is ``gate`` signed off in this decision log? The LAST row that
    begins like a sign-off of the gate must be the agreed text, and its number must be used once. ``SIGNOFF_RULE``: it is taken back in its own row only; what
    later rows say about it is a warning (``signoff_warnings``). ``pid`` / ``commit``: it must be this row and this freeze commit."""
    rows = [(m.group(1), m.group(2), m.group(0)) for m in re.finditer(r"^\| (P-[0-9]+) \| (.*)$", (text or "").replace("\r", ""), re.M)]
    heads = [i for i, (_, body, _r) in enumerate(rows) if re.match(rf"[ \t*]*{gate}[ \t*]+signed[ -]?off", body, re.I | re.A)]
    i = heads[-1] if heads else None
    if pid is not None and pid in [p for p, _, _r in rows] and (i is None or rows[i][0] != pid):
        what = "is not a" if pid not in [rows[h][0] for h in heads] else "is no longer the last"
        return [f"decision row {pid} {what} {gate} sign-off row"] + _commit_problems(next(r for p, _, r in rows if p == pid), pid, commit)
    if i is None:
        return [f"{gate} is not signed off: no row begins with the agreed text"]
    p, _, row = rows[i]
    m = SIGNOFF_TEXT[gate].fullmatch(row)
    probs = [] if m else [f"decision row {p} is not a {gate} sign-off row in the one agreed text (nothing may be changed or added in it)"]
    probs += _commit_problems(row, p, commit)
    if sum(q == p for q, _, _r in rows) != 1:
        probs.append(f"the number {p} is used for more than one row")
    return probs


def signoff_warnings(text: str, gate: str = "G4") -> list[str]:
    """Later rows that name the standing sign-off and hold a word that may mean a withdrawal. Printed for a person to read; never a refusal."""
    rows = [(m.group(1), m.group(2)) for m in re.finditer(r"^\| (P-[0-9]+) \| (.*)$", (text or "").replace("\r", ""), re.M)]
    heads = [i for i, (_, body) in enumerate(rows) if re.match(rf"[ \t*]*{gate}[ \t*]+signed[ -]?off", body, re.I | re.A)]
    if not heads:
        return []
    p = rows[heads[-1]][0]
    return [f"WARNING: row {q} talks about the {gate} sign-off {p} in words that may take it back. It does not count: {SIGNOFF_RULE}" for q, r in rows[heads[-1] + 1:]
            if (re.search(rf"\b{p}\b", r) or re.search(rf"\b{gate}\b[^|]{{0,60}}\b(sign(ed)?[ -]?off|gate|open)", r, re.I)) and TAKEN_BACK.search(r)]


def _commit_problems(row: str, pid: str, commit: str | None) -> list[str]:
    if commit is None or commit in _SIGNOFF_COMMIT.findall(row):
        return []
    return [f"decision row {pid} does not quote the freeze commit {commit[:12]} in full as 'freeze commit {commit}'"]


def signoff_row_problems(row: str, pid: str, commit: str) -> list[str]:
    """One row alone, without the rows after it (``pin_problems`` asks ``signoff_problems`` with the whole log)."""
    return signoff_problems(row, "G4", pid, commit)


def _in_pycache(status_line: str) -> bool:
    return "__pycache__" in status_line[3:].strip().strip('"').split("/")


def import_dir_problems(git, commit: str, rel_dir: str, frozen_paths: list[str]) -> list[str]:
    """Importable files in the folder the adapter puts on ``sys.path`` (``rel_dir``) that are not frozen and are
    untracked, ignored, changed in the checkout or changed since ``commit`` (review D53-L3). Fails closed."""
    def importable(path: str) -> bool:
        parts = path.split("/")
        return path.endswith(IMPORTABLE_SUFFIXES) and "__pycache__" not in parts and path not in frozen_paths
    try:
        st = [x[3:].strip().strip('"') for x in git("status", "--porcelain", "--untracked-files=all", "--ignored",
                                                     "--", rel_dir).splitlines() if x.strip()]
        diff = [x.strip() for x in git("diff", "--name-only", commit, "HEAD", "--", rel_dir).splitlines()
                if x.strip()]
    except (GitError, OSError) as e:
        return [f"cannot verify the import folder {rel_dir} ({type(e).__name__}: {e}); refusing"]
    bad = sorted({x for x in st + diff if importable(x)})
    if bad:
        return [f"importable files in the adapter's import folder {rel_dir} are not the frozen ones (untracked, "
                f"ignored or changed since the freeze commit {commit[:12]}): {bad[:10]}"]
    return []


def manifest_entry(pin: dict) -> dict:
    return {k: pin[k] for k in ENTRY_FIELDS}


def resume_problems(recorded, pin: dict) -> list[str]:
    """A resume must use the pin the first start recorded."""
    if recorded != manifest_entry(pin):
        return [f"G4 freeze pin differs from the one the run's first start recorded ({recorded!r} != "
                f"{manifest_entry(pin)!r})"]
    return []


def load_pin(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
