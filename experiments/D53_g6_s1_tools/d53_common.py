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


def decision_log_texts(repo: Path = REPO, git: str = "git") -> list[tuple[str, str]]:
    """[(source, text)]: the checkout's docs/DECISION_LOG.md, then the committed main:docs/DECISION_LOG.md (read-only
    through git; absent sources are skipped), as s1_compile.sh R2 reads them."""
    out = []
    p = Path(repo) / DECISION_LOG_REL
    if p.is_file():
        out.append((f"{DECISION_LOG_REL} (checkout)", p.read_text(encoding="utf-8", errors="replace")))
    try:
        r = subprocess.run([git, "--no-optional-locks", "-C", str(repo), "show", f"main:{DECISION_LOG_REL}"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            out.append((f"main:{DECISION_LOG_REL} (committed)", r.stdout))
    except OSError:
        pass
    return out


def find_row(texts: list[tuple[str, str]], pid: str) -> tuple[str | None, str | None]:
    for src, t in texts:
        row = decision_row(t, pid)
        if row:
            return row, src
    return None, None


def approval_problems(texts: list[tuple[str, str]], pid, must_mention=("G6",), must_quote=()) -> tuple[list, str, str]:
    """A user approval row: ``pid`` is P-NNN, is a row of the checkout's or main's decision log, mentions every
    ``must_mention`` token and quotes every ``must_quote`` string. Returns (problems, row, source)."""
    if not pid:
        return ["no --approval P-NNN given (a G6 machine-time approval row of docs/DECISION_LOG.md is required)"], "", ""
    if not _PID.fullmatch(str(pid)):
        return [f"--approval {pid!r} is not a decision-log id of the form P-NNN"], "", ""
    row, src = find_row(texts, pid)
    if row is None:
        return [f"approval {pid} is not a row of docs/DECISION_LOG.md (checkout or main)"], "", ""
    probs = [f"decision-log row {pid} does not mention {m}" for m in must_mention if m not in row]
    probs += [f"decision-log row {pid} does not quote {q}" for q in must_quote if q not in row]
    return probs, row, src
