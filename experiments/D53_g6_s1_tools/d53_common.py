"""D53 shared constants and helpers (UNSCORED; DRAFT PROPOSAL; no MuJoCo).

The proposed G6 development sub-block (G-7 option (iii), ``G6_DECISIONS_SHEET.md``; NOT registered, NOT approved on
2026-12-19): trial seeds 52000-52099, draw = seed + 700000 + 1000 r (r <= 5), stage S = ``random_moves`` with L_s = 10
(the S0 / S1 stage-S rule). The S1 pilot Part 2 would use 52000-52002 (``S1_PILOT_PLAN.md`` §1).
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D49 = REPO / "experiments" / "D49_g6_offline"
if str(D49) not in sys.path:
    sys.path.insert(0, str(D49))

DEV_SUB_BLOCK = (52000, 52099)          # G-7 (iii) first-run seeds (PROPOSAL)
DRAW_OFFSET, DRAW_STEP, RMAX = 700000, 1000, 5
STAGE_KIND, L_S = "random_moves", 10
S1P2_SEEDS = (52000, 52001, 52002)      # S1_PILOT_PLAN.md §1 Part 2
DECISION_LOG_REL = "docs/DECISION_LOG.md"
_PID = re.compile(r"P-\d+")


def sha256_file(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def in_dev_block(seed) -> bool:
    return isinstance(seed, int) and not isinstance(seed, bool) and DEV_SUB_BLOCK[0] <= seed <= DEV_SUB_BLOCK[1]


def decision_row(text: str | None, pid: str) -> str | None:
    if not text or not _PID.fullmatch(str(pid)):
        return None
    m = re.search(rf"^\| {re.escape(pid)} \|.*$", text.replace("\r", ""), re.M)
    return m.group(0) if m else None


DECISION_LOG_HEAD_SOURCE = f"HEAD:{DECISION_LOG_REL} (committed)"
WINDOWS_GIT = "git.exe"
# D53-H1: words that make a decision-log row something other than an approval (case-insensitive substrings).
APPROVAL_WORD = "approved"
APPROVAL_NEGATIONS = ("not approved", "unapproved", "disapproved", "withdrawn", "revoked", "rejected", "refused",
                      "deferred", "denied", "superseded", "cancelled", "canceled", "to be approved", "not yet", "if approved", "once approved",
                      "conditional", "in principle", "unless", "subject to", "standing approval")
USER_YES = re.compile(r"APPROVED \(USER DECISION \d{4}-\d\d-\d\d\)")       # the last cell of a row that lets something run (review L4)
STANDING_YES = "APPROVED (USER STANDING APPROVAL, P-214)"                 # enough for a planning decision, never for a run
# whole words that mean "not decided" (closing check of 2026-12-24); a real approval row has to do without them
APPROVAL_OPEN = re.compile(r"\b(open|pending|proposed|proposal|await\w*|undecided)\b", re.I)


def auto_git(repo: Path):
    """(git runner, "git" | "git.exe") for ``repo``: WSL / native git if it can read the tree, else git.exe with the
    Windows path through WSL interop (WSL git cannot read a Windows-created worktree; review D53 §3 item 4: shared by
    ``g4_freeze_pin.py`` and ``real_start``). Raises ``g4_freeze.GitError`` when neither can."""
    import shutil

    from rubiknetic.g6 import g4_freeze as G4F
    g = G4F.git_runner(repo)
    rc, _ = g("rev-parse", "--verify", "HEAD", ok=None)
    if rc == 0:
        return g, "git"
    if shutil.which(WINDOWS_GIT) and shutil.which("wslpath"):
        w = subprocess.run(["wslpath", "-w", str(repo)], capture_output=True, text=True).stdout.strip()
        if w:
            g2 = G4F.git_runner(w, WINDOWS_GIT)
            rc, _ = g2("rev-parse", "--verify", "HEAD", ok=None)
            if rc == 0:
                return g2, WINDOWS_GIT
    raise G4F.GitError(f"neither git nor git.exe can read {repo}")


def decision_log_texts(repo: Path = REPO, git=None) -> list[tuple[str, str]]:
    """[(source, text)]: the COMMITTED ``HEAD:docs/DECISION_LOG.md`` of ``repo``, read through git (D53-M1: a row that
    exists only in the working copy, or only on another branch, is never an approval; the checkout file is not read).
    ``git``: a ``g4_freeze.git_runner``-style callable, an executable name, or None (``auto_git``). Empty when git
    cannot read it (the caller then refuses: no row)."""
    from rubiknetic.g6 import g4_freeze as G4F
    try:
        if git is None:
            git, _ = auto_git(Path(repo))
        elif isinstance(git, str):
            git = G4F.git_runner(repo, git)
        rc, out = git("show", f"HEAD:{DECISION_LOG_REL}", ok=None)
    except (OSError, G4F.GitError):
        return []
    return [(DECISION_LOG_HEAD_SOURCE, out)] if rc == 0 and out else []


def find_row(texts: list[tuple[str, str]], pid: str) -> tuple[str | None, str | None]:
    for src, t in texts:
        row = decision_row(t, pid)
        if row:
            return row, src
    return None, None


def approval_problems(texts: list[tuple[str, str]], pid, must_mention=("G6",), must_quote=(),
                      require_approved: bool = True, standing_ok: bool = False) -> tuple[list, str, str]:
    """A user approval row: ``pid`` is P-NNN and a row of the given (committed) decision-log texts, mentions every
    ``must_mention`` token, quotes every ``must_quote`` string, and (``require_approved``) says "approved" without a
    negation (``APPROVAL_NEGATIONS``: "not approved", "withdrawn", "deferred", ...). Returns (problems, row, source).
    D53-H1: callers pass the trial list's ``registered_list_sha256`` in ``must_quote``, so a row approves one list.
    The last cell must be the user's own yes, ``USER_YES``. ``standing_ok`` (planning decisions only): ``STANDING_YES`` is enough as well.
    A decision is withdrawn in its own row; a withdrawal in another row is not seen here."""
    if not pid:
        return ["no --approval P-NNN given (a G6 machine-time approval row of docs/DECISION_LOG.md is required)"], "", ""
    if not _PID.fullmatch(str(pid)):
        return [f"--approval {pid!r} is not a decision-log id of the form P-NNN"], "", ""
    row, src = find_row(texts, pid)
    if row is None:
        return [f"approval {pid} is not a row of the committed {DECISION_LOG_REL} at HEAD"], "", ""
    probs = [f"decision-log row {pid} does not mention {m}" for m in must_mention if m not in row]
    same = [x for _, t in texts for x in t.replace("\r", "").splitlines() if x.lstrip().startswith(f"| {pid} |")]
    if len(same) != 1:
        probs.append(f"the decision log has {len(same)} rows with the number {pid}; which one counts is not guessed")
    probs += [f"decision-log row {pid} does not quote {q}" for q in must_quote if not q or q not in row]
    if require_approved:
        low = row.lower()
        if APPROVAL_WORD not in low:
            probs.append(f"decision-log row {pid} does not say '{APPROVAL_WORD}'")
        neg = [w for w in APPROVAL_NEGATIONS if w in low] + sorted({w.lower() for w in APPROVAL_OPEN.findall(row)})
        cells = [c.strip(" *") for c in row.strip().strip("|").split("|")]
        standing = standing_ok and len(cells) > 2 and cells[-1] == STANDING_YES
        if standing:
            neg = [w for w in neg if w != "standing approval"]
        if not standing and (len(cells) < 3 or not USER_YES.fullmatch(cells[-1])):
            probs.append(f"decision-log row {pid}: its last cell is {cells[-1]!r}, not 'APPROVED (USER DECISION yyyy-mm-dd)', the user's own yes")
        if neg:
            probs.append(f"decision-log row {pid} is not an approval (it says {neg})")
    return probs, row, src


def planned_decision_problems(texts, pid, item: str) -> list[str]:
    """The row that closes a planning item of ``g6_go.PLANNED`` (``item``: "G-32" or "G-9"). It starts nothing, so the standing approval is enough."""
    return approval_problems(texts, pid, must_mention=("G6", item), standing_ok=True)[0]


# ---- the sign-off rows of G4 and G5, read by the list builder and by the start of a camera list
SIGNED = {"G4": re.compile(r"\*\*G4 signed off[^*]*freeze commit `?[0-9a-f]{40}`?"),     # the words of s1_compile.sh
          "G5": re.compile(r"\*\*G5 SIGNED OFF: PASS\b")}                                     # PROPOSAL, in the form of rows P-95 and P-144


def signed_off(texts, gate: str) -> bool:
    """Exactly one row begins its text with the sign-off words of the gate, the row stands (``approval_problems``: one row with its number, the user's
    own yes, no word that takes it back), and no row begins with "... sign-off withdrawn". A row that only mentions a sign-off never counts."""
    rows = [(m.group(1), m.group(2)) for _, t in texts for x in t.replace("\r", "").splitlines() for m in [re.match(r"\| (P-\d+) \| (.*)$", x)] if m]
    hits = [pid for pid, text in rows if SIGNED[gate].match(text)]
    failed = any(re.search(rf"\b{gate} SIGNED OFF: (?!PASS\b)", text) for pid, text in rows if pid in hits)
    gone = any(re.match(rf"\*\*{gate} sign-off withdrawn", text, re.I) for _, text in rows)
    return len(hits) == 1 and not gone and not failed and not approval_problems(texts, hits[0], must_mention=(gate,), require_approved=True)[0]
