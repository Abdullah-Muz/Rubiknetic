"""G4 unused-seed search for a proposed scored seed block (readiness gap G1; PROPOSAL tool, UNSCORED, read-only; no
MuJoCo, no compile, nothing written except the optional --out report).

Why: candidate pre-registration §3.4 decides the scored block "after the unused-seed search ... is repeated and
recorded at the freeze (not yet done)"; the 2026-12-08 search and the P-196 audit (`pilot_r2/README.md` "Seed audit")
were done by hand. This script repeats that method so the record is reproducible. It does not choose, draw or write a
seed list: it only reports where the numbers of a block the caller names already occur.

What is searched (P-196 method: file names, every text file < 3 MB by content, every local branch; then hits read by
hand):
  * the block's trial seeds lo-hi and its draw images seed + offset + step r, r = 0..rmax (draft §3.3 (1), (3));
  * file names of the content root, of every --names-root and of every path on every local branch (`git ls-tree`):
    plan files `seq_<draw>.json`, record files `..._s<seed>.<ext>` / `s<seed>.<ext>`, `trace_<seed>_*`,
    `signals_<seed>_*`;
  * JSON content: integers under seed / draw keys (`seed`, `seeds`, `draw_seed`, `seed_ranges`, ...; the `seed` of a
    plan file `seq_*.json` is its draw), `tid` / key strings `s<seed>`, plan references `seq_<draw>.json`. These are
    records, trial lists, manifests and plans: STRONG evidence of use;
  * LEDGER / STARTS lines (record ledgers): STRONG;
  * other text (`.md .py .sh .txt .csv ...`): ranges `a-b`, `range(a, b)` (end exclusive) and whole-number tokens:
    REVIEW (read by hand, as P-196 did; most are the registration text itself). `docs/DECISION_LOG.md` hits carry
    their row id (P-nnn) as "approval" evidence;
  * draw-offset definitions (`DRAW_OFFSET = N`, `seed + N`, `--offset N`) anywhere: listed for review (another offset
    could map another seed space onto this block's draws).
  Tokens inside a hex run of 16+ characters (hashes) are skipped and counted. Files over --max-bytes and binary files
  are not read; their names are still checked and the oversize ones are listed.

Never read (refusal, exit 2, if a root lies inside one): `experiments/E9_scored_g4/pilot_r2/run` and
`experiments/E9_scored_g4/pilot_r2/logs` of every root and of every branch (PR2 may be running; its seeds count as
used from its committed `pilot_r2/trials.json`, which is read and reported on its own line).

Acknowledged uses: a STRONG hit in a file on the acknowledged list does not fail the search; it is reported with its
note and source. Built in (FACT, candidate §3.4 "Checked (2026-12-08)", lines "FACT since then"): the planner-only
draws file `D28_g4_planner/results/coverage_x56_533000.json` and the synthetic records of `tests/test_g4_criteria.py`
("neither is a simulation start"). `--ack FILE` adds user-approved entries (JSON list of {"path": glob, "note",
"source"}); `--own GLOB` names the block's own registration artifacts (the registered list, its compiled plans and
compile summary) when the search is repeated at the freeze. Adding an entry is the user's decision.

Verdict: PASS when no STRONG hit outside the acknowledged list; FAIL otherwise. REVIEW hits never decide the verdict;
they are listed with file:line for the hand reading the record needs.

Usage (WSL, worktree root):
  python -B experiments/E9_scored_g4/seed_search.py --seeds LO-HI [--offset 500000 --step 1000 --rmax 5]
        [--root DIR] [--names-root DIR ...] [--no-branches] [--git GIT] [--ack FILE] [--own GLOB ...]
  (in a worktree made by Windows git, pass --git "/mnt/c/Program Files/Git/cmd/git.exe": WSL git cannot read its
  .git file; the tree scan of a worktree over /mnt/c takes about 5-6 min, measured 2026-12-19 with a fake block)
        [--max-bytes N] [--out REPORT.json]
Exit codes: 0 PASS, 1 FAIL, 2 refused or unusable input, 3 tool error.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MAX_BYTES = 3_000_000                       # P-196: "every text file < 3 MB"
FORBIDDEN_REL = ("experiments/E9_scored_g4/pilot_r2/run", "experiments/E9_scored_g4/pilot_r2/logs")
PR2_TRIALS_REL = "experiments/E9_scored_g4/pilot_r2/trials.json"
SELF_REL = ("experiments/E9_scored_g4/seed_search.py", "experiments/E9_scored_g4/test_seed_search.py")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "node_modules", ".mypy_cache", ".ruff_cache"}
BINARY_EXT = {".npz", ".npy", ".gz", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".stl", ".obj", ".zip", ".mp4", ".pkl",
              ".pt", ".bin", ".pyc", ".tar", ".whl", ".xlsx", ".docx", ".so", ".dll", ".exe", ".h5", ".msh"}
JSON_EXT = {".json", ".jsonl"}
LEDGER_NAMES = {"LEDGER.txt", "STARTS.txt", "SELFCHECK_RUNS.txt"}
ACKNOWLEDGED = (                            # FACT: candidate §3.4 "Checked (2026-12-08)", "FACT since then"
    {"path": "experiments/D28_g4_planner/results/coverage_x56_533000.json",
     "note": "planner-only draws 533000-533999 (a01ce92); not a simulation start",
     "source": "PREREG_REV3_CANDIDATE.md §3.4 'Checked (2026-12-08)'"},
    {"path": "tests/test_g4_criteria.py",
     "note": "synthetic test records (seeds 33000-33503), no simulation",
     "source": "PREREG_REV3_CANDIDATE.md §3.4 'Checked (2026-12-08)'"},
)

SEED_KEYS = {"seed", "seeds", "trial_seed", "trial_seeds", "seed0", "scored_seeds", "base_seed", "seed_ranges",
             "seed_range", "tour_seed", "sim_seed", "rerun_seeds", "seed_sub_blocks", "seed_lo", "seed_hi"}
DRAW_KEYS = {"draw_seed", "draw_seeds", "draw", "draws", "scramble_seed", "plan_draw", "seq_seed"}
RANGE_KEYS = {"seed_ranges", "seed_range", "seed_sub_blocks", "draw_range"}
TID_KEYS = {"tid", "trial", "trial_id", "key", "name", "selfcheck_rerun", "record"}
NUM = re.compile(r"(?<![\d.])(\d{4,7})(?![\d]|\.\d)")
RANGE = re.compile(r"(?<![\d.])(\d{4,7})\s*(?:-|–|—|\.\.)\s*(\d{4,7})(?![\d]|\.\d)")
PYRANGE = re.compile(r"range\(\s*(\d{4,7})\s*,\s*(\d{4,7})\s*[,)]")
HEXRUN = re.compile(r"[0-9a-fA-F]{16,}")
OFFSET = re.compile(r"(?:DRAW_OFFSET\w*\s*(?:,\s*\w+\s*)*[=:]\s*|(?:\bs|\bs_i|seed)\s*\+\s*|--offset[= ]\s*)(\d{5,7})"
                    r"(?![\d]|\.\d)")
ROW = re.compile(r"^\|\s*(P-\d+)\s*\|")
PLAN_NAME = re.compile(r"(?:^|[_/])seq_(\d{4,7})\.json$")
REC_NAMES = (re.compile(r"(?:^|[_\-/])s(\d{4,6})(?=[._\-])"), re.compile(r"(?:^|[_/])trace_(\d{4,6})(?=[._\-])"),
             re.compile(r"(?:^|[_/])signals_(\d{4,6})(?=[._\-])"))
STR_SEED = re.compile(r"(?:^|[_/\-])s(\d{4,6})(?:[._/\-]|$)")
STR_PLAN = re.compile(r"seq_(\d{4,7})\.json")


class Refused(Exception):
    """Refusal of the search (exit 2)."""


@dataclass(frozen=True)
class Block:
    lo: int
    hi: int
    offset: int = 500000                     # §3.3 (1): draw = seed + 500000 (+ 1000 r, §3.3 (3))
    step: int = 1000
    rmax: int = 5

    def draw_images(self) -> list[tuple[int, int, int]]:
        return [(r, self.lo + self.offset + self.step * r, self.hi + self.offset + self.step * r)
                for r in range(self.rmax + 1)]

    def space_of(self, v: int) -> str | None:
        """'seed', 'draw r=<r>' or None."""
        if self.lo <= v <= self.hi:
            return "seed"
        for r, a, b in self.draw_images():
            if a <= v <= b:
                return f"draw r={r}"
        return None

    def overlaps(self, a: int, b: int) -> str | None:
        if a > b:
            return None
        if a <= self.hi and self.lo <= b:
            return "seed"
        for r, x, y in self.draw_images():
            if a <= y and x <= b:
                return f"draw r={r}"
        return None


@dataclass
class Hit:
    source: str                              # "tree", "names:<root>", "branch:<name>", "pr2"
    path: str
    line: int | None
    value: str                               # the number or range found
    space: str                               # "seed" or "draw r=<r>"
    kind: str
    strength: str                            # "STRONG" or "REVIEW"
    excerpt: str = ""
    row: str | None = None
    ack: str | None = None
    also: list = field(default_factory=list)

    def where(self) -> str:
        loc = self.path if self.source in ("tree", "pr2") else f"{self.source}:{self.path}"
        return f"{loc}:{self.line}" if self.line else loc


def _norm(rel: str) -> str:
    rel = rel.replace(os.sep, "/")
    while rel.startswith("./"):
        rel = rel[2:]
    return "" if rel == "." else rel


def forbidden(rel: str) -> bool:
    rel = _norm(rel)
    return any(rel == f or rel.startswith(f + "/") for f in FORBIDDEN_REL)


def check_root(root: Path) -> None:
    """Refuse a root that lies inside a forbidden folder of any repository (a path ending .../pilot_r2/run|logs...)."""
    p = root.resolve().as_posix()
    for f in FORBIDDEN_REL:
        if f"/{f}/" in p + "/":
            raise Refused(f"root {root} lies inside {f}, which this search never reads (PR2 may be running; P-196 "
                          f"counts PR2 from {PR2_TRIALS_REL})")


# ---- scanning ----------------------------------------------------------------------------------------------------------
def name_hits(rel: str, block: Block, source: str) -> list[Hit]:
    out = []
    base = rel.rsplit("/", 1)[-1]
    m = PLAN_NAME.search(rel)
    if m:
        sp = block.space_of(int(m.group(1)))
        if sp and sp != "seed":
            out.append(Hit(source, rel, None, m.group(1), sp, "plan_filename", "STRONG"))
    for pat in REC_NAMES:
        for m in pat.finditer(base):
            sp = block.space_of(int(m.group(1)))
            if sp == "seed":
                out.append(Hit(source, rel, None, m.group(1), sp, "record_filename", "STRONG"))
    return out


def _hex_spans(line: str) -> list[tuple[int, int]]:
    return [m.span() for m in HEXRUN.finditer(line)]


def _inside(pos: int, spans) -> bool:
    return any(a <= pos < b for a, b in spans)


def text_hits(rel: str, text: str, block: Block, source: str, stats: dict) -> list[Hit]:
    out = []
    base = rel.rsplit("/", 1)[-1]
    ledger = base in LEDGER_NAMES
    dlog = rel.endswith("docs/DECISION_LOG.md")
    for i, line in enumerate(text.splitlines(), 1):
        if not any(c.isdigit() for c in line):
            continue
        hexs = _hex_spans(line)
        covered: list[tuple[int, int]] = []
        found = []
        for pat, excl in ((PYRANGE, True), (RANGE, False)):
            for m in pat.finditer(line):
                if _inside(m.start(), covered):
                    continue
                a, b = int(m.group(1)), int(m.group(2))
                b = b - 1 if excl else b
                covered.append(m.span())
                sp = block.overlaps(a, b)
                if sp:
                    found.append((m.group(0), sp, "text_range"))
        for m in NUM.finditer(line):
            if _inside(m.start(), covered):
                continue
            if _inside(m.start(), hexs):
                if block.space_of(int(m.group(1))):
                    stats["hash_substrings_skipped"] = stats.get("hash_substrings_skipped", 0) + 1
                continue
            sp = block.space_of(int(m.group(1)))
            if sp:
                found.append((m.group(1), sp, "text_token"))
        if not found:
            continue
        row = None
        if dlog:
            mr = ROW.match(line)
            row = mr.group(1) if mr else None
        for val, sp, kind in found:
            if ledger:
                kind, strength = "ledger_line", "STRONG"
            elif dlog:
                kind, strength = "approval", "REVIEW"
            else:
                strength = "REVIEW"
            out.append(Hit(source, rel, i, val, sp, kind, strength, line.strip()[:160], row))
    return out


def offset_lines(rel: str, text: str, source: str) -> list[dict]:
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in OFFSET.finditer(line):
            out.append({"where": (rel if source == "tree" else f"{source}:{rel}") + f":{i}", "offset": int(m.group(1)),
                        "excerpt": line.strip()[:160]})
    return out


def _line_of(lines: list[str], token: str, cache: dict) -> int | None:
    if token in cache:
        return cache[token]
    pat = re.compile(r"(?<![\d.])" + re.escape(token) + r"(?![\d]|\.\d)")
    cache[token] = next((i for i, ln in enumerate(lines, 1) if pat.search(ln)), None)
    return cache[token]


def json_hits(rel: str, text: str, block: Block, source: str, stats: dict) -> list[Hit] | None:
    """STRONG / REVIEW hits of a JSON (or JSON-lines) file; None if it does not parse (then scanned as text)."""
    try:
        docs = [json.loads(text)]
    except ValueError:
        try:
            docs = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
        except ValueError:
            return None
    lines = text.splitlines()
    cache: dict = {}
    is_plan = PLAN_NAME.search(rel) is not None
    out: list[Hit] = []

    def add(val: int | str, sp: str, kind: str, strength: str) -> None:
        tok = str(val)
        ln = _line_of(lines, tok, cache)
        out.append(Hit(source, rel, ln, tok, sp, kind, strength, lines[ln - 1].strip()[:160] if ln else ""))

    def walk(node, key: str | None) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if isinstance(k, str):
                    for m in STR_SEED.finditer(k):
                        if block.space_of(int(m.group(1))) == "seed":
                            add(m.group(1), "seed", "json_key_name", "STRONG")
                walk(v, k)
        elif isinstance(node, list):
            k = (key or "").lower()
            if k in RANGE_KEYS and len(node) == 2 and all(isinstance(x, int) and not isinstance(x, bool) for x in node):
                sp = block.overlaps(node[0], node[1])
                if sp:
                    add(node[0], sp, "json_seed_range", "STRONG")
                return
            for v in node:
                walk(v, key)
        elif isinstance(node, bool) or node is None:
            return
        elif isinstance(node, int):
            sp = block.space_of(node)
            if not sp:
                return
            k = (key or "").lower()
            if k in SEED_KEYS or k in DRAW_KEYS or (is_plan and k == "seed"):
                add(node, sp, "json_seed_field", "STRONG")
            else:
                add(node, sp, "json_other_int", "REVIEW")
        elif isinstance(node, str):
            for m in STR_PLAN.finditer(node):
                sp = block.space_of(int(m.group(1)))
                if sp and sp != "seed":
                    add(m.group(1), sp, "json_plan_ref", "STRONG")
            for m in STR_SEED.finditer(node):
                if block.space_of(int(m.group(1))) == "seed":
                    add(m.group(1), "seed", "json_tid", "STRONG" if (key or "").lower() in TID_KEYS or "/" in node
                        else "REVIEW")

    for d in docs:
        walk(d, None)
    return out


def scan_blob(rel: str, data: bytes, block: Block, source: str, stats: dict, offsets: list) -> list[Hit]:
    """Content hits of one file (name hits are separate)."""
    if b"\0" in data[:8192]:
        stats["binary_skipped"] = stats.get("binary_skipped", 0) + 1
        return []
    text = data.decode("utf-8", errors="replace")
    offsets += offset_lines(rel, text, source)
    if Path(rel).suffix.lower() in JSON_EXT:
        hits = json_hits(rel, text, block, source, stats)
        if hits is not None:
            return hits
    return text_hits(rel, text, block, source, stats)


def _readable(rel: str, size: int, max_bytes: int, stats: dict) -> bool:
    if Path(rel).suffix.lower() in BINARY_EXT:
        stats["binary_skipped"] = stats.get("binary_skipped", 0) + 1
        return False
    if size > max_bytes:
        stats.setdefault("oversize_not_read", []).append(rel)
        return False
    return True


def walk_tree(root: Path, names_only: bool = False):
    """(rel, path) of every file under root, pruning SKIP_DIRS and the forbidden folders before listing them."""
    for dp, dns, fns in os.walk(root):
        rel_dir = _norm(os.path.relpath(dp, root))
        keep = []
        for d in sorted(dns):
            r = f"{rel_dir}/{d}" if rel_dir else d
            if d in SKIP_DIRS or forbidden(r):
                continue
            keep.append(d)
        dns[:] = keep
        for f in sorted(fns):
            r = f"{rel_dir}/{f}" if rel_dir else f
            if not forbidden(r):
                yield r, Path(dp) / f


def scan_tree(root: Path, block: Block, max_bytes: int, stats: dict, offsets: list) -> list[Hit]:
    hits: list[Hit] = []
    n = 0
    for rel, p in walk_tree(root):
        n += 1
        hits += name_hits(rel, block, "tree")
        if rel in SELF_REL:
            continue
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if not _readable(rel, size, max_bytes, stats):
            continue
        try:
            data = p.read_bytes()
        except OSError as e:
            stats.setdefault("unreadable", []).append(f"{rel}: {type(e).__name__}")
            continue
        hits += scan_blob(rel, data, block, "tree", stats, offsets)
    stats["tree_files"] = n
    return hits


def scan_names(root: Path, block: Block, stats: dict) -> list[Hit]:
    hits: list[Hit] = []
    n = 0
    for rel, _ in walk_tree(root):
        n += 1
        hits += name_hits(rel, block, f"names:{root}")
    stats.setdefault("names_roots", {})[str(root)] = n
    return hits


def _git(git: str, root: Path, *args: str) -> str:
    # cwd, not -C: from WSL, a Windows git.exe (needed for worktrees made by Windows git, whose .git file holds a
    # Windows path) gets the translated working folder but not a translated -C argument
    r = subprocess.run([git, *args], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[:300]}")
    return r.stdout


def list_branches(root: Path, git: str) -> list[str]:
    return [b for b in _git(git, root, "for-each-ref", "--format=%(refname:short)", "refs/heads/").splitlines()
            if b.strip()]


def scan_branches(root: Path, block: Block, git: str, max_bytes: int, stats: dict, offsets: list,
                  branches: list[str] | None = None) -> list[Hit]:
    """Every path of every local branch (names), and every distinct blob once (content), skipping forbidden paths."""
    branches = list_branches(root, git) if branches is None else branches
    blobs: dict = {}                          # sha -> (size, [(branch, path), ...])
    hits: list[Hit] = []
    seen_names: set = set()
    for br in branches:
        out = subprocess.run([git, "ls-tree", "-r", "-l", "-z", br], cwd=root, capture_output=True)
        if out.returncode != 0:
            raise RuntimeError(f"git ls-tree {br}: {out.stderr.decode(errors='replace')[:300]}")
        for ent in out.stdout.split(b"\0"):
            if not ent:
                continue
            meta, path = ent.split(b"\t", 1)
            mode, typ, sha, size = meta.decode().split()
            rel = path.decode("utf-8", errors="replace")
            if typ != "blob" or forbidden(rel):
                continue
            if (rel, br) not in seen_names:
                seen_names.add((rel, br))
                for h in name_hits(rel, block, f"branch:{br}"):
                    hits.append(h)
            if rel in SELF_REL:
                continue
            blobs.setdefault(sha, [int(size) if size.isdigit() else 0, []])[1].append((br, rel))
    stats["branches"] = branches
    todo = []
    for sha, (size, where) in blobs.items():
        rel = where[0][1]
        if _readable(rel, size, max_bytes, stats):
            todo.append(sha)
    stats["branch_blobs_read"] = len(todo)
    if not todo:
        return hits
    pr = subprocess.Popen([git, "cat-file", "--batch"], cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for sha in todo:
            pr.stdin.write(sha.encode() + b"\n")
            pr.stdin.flush()
            header = pr.stdout.readline().split()
            if len(header) < 3 or header[1] == b"missing":
                continue
            data = pr.stdout.read(int(header[2]))
            pr.stdout.read(1)
            br, rel = blobs[sha][1][0]
            hs = scan_blob(rel, data, block, f"branch:{br}", stats, offsets)
            others = [f"{b}:{p}" for b, p in blobs[sha][1][1:]]
            for h in hs:
                h.also = others[:10] + ([f"... {len(others) - 10} more"] if len(others) > 10 else [])
            hits += hs
    finally:
        pr.stdin.close()
        pr.wait()
    return hits


def pr2_seeds(root: Path, block: Block) -> tuple[dict, list[Hit]]:
    """PR2 counts as in use from its committed trial list (never from pilot_r2/run or logs)."""
    p = root / PR2_TRIALS_REL
    if not p.is_file():
        return {"file": PR2_TRIALS_REL, "present": False}, []
    doc = json.loads(p.read_text(encoding="utf-8"))
    seeds = sorted(t["seed"] for t in doc.get("trials", []) if isinstance(t.get("seed"), int))
    draws = sorted(t["draw_seed"] for t in doc.get("trials", []) if isinstance(t.get("draw_seed"), int))
    hits = []
    for v in seeds + draws:
        sp = block.space_of(v)
        if sp:
            hits.append(Hit("pr2", PR2_TRIALS_REL, None, str(v), sp, "pr2_trial", "STRONG"))
    return {"file": PR2_TRIALS_REL, "present": True, "seeds": seeds, "draws": draws,
            "disjoint_from_block": not hits}, hits


# ---- classification and report -------------------------------------------------------------------------------------
def load_ack(path: Path | None, own: list[str]) -> list[dict]:
    acks = [dict(a, origin="builtin") for a in ACKNOWLEDGED]
    if path is not None:
        try:
            extra = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise Refused(f"--ack {path}: {type(e).__name__}: {e}") from e
        if not isinstance(extra, list) or not all(isinstance(a, dict) and isinstance(a.get("path"), str)
                                                   and a.get("note") and a.get("source") for a in extra):
            raise Refused(f"--ack {path}: must be a JSON list of {{'path', 'note', 'source'}}")
        acks += [dict(a, origin=str(path)) for a in extra]
    acks += [{"path": g, "note": "the block's own registration artifact (--own)", "source": "command line",
              "origin": "own"} for g in own]
    return acks


def apply_ack(hits: list[Hit], acks: list[dict]) -> None:
    for h in hits:
        for a in acks:
            if fnmatch.fnmatchcase(h.path, a["path"]):
                h.ack = f"{a['note']} [{a['source']}]"
                break


def group(hits: list[Hit]) -> list[dict]:
    """One entry per (source, path, kind, strength, ack): values compressed, first lines kept (cap 20)."""
    g: dict = {}
    for h in hits:
        k = (h.source, h.path, h.kind, h.strength, h.ack)
        e = g.setdefault(k, {"where": h.where().rsplit(":", 1)[0] if h.line else h.where(), "source": h.source,
                             "path": h.path, "kind": h.kind, "strength": h.strength, "ack": h.ack, "values": [],
                             "lines": [], "rows": [], "excerpts": [], "spaces": [], "also": h.also})
        if h.value not in e["values"]:
            e["values"].append(h.value)
        if h.space not in e["spaces"]:
            e["spaces"].append(h.space)
        if h.line and h.line not in e["lines"] and len(e["lines"]) < 20:
            e["lines"].append(h.line)
            if h.excerpt and len(e["excerpts"]) < 3:
                e["excerpts"].append(f"{h.line}: {h.excerpt}")
        if h.row and h.row not in e["rows"]:
            e["rows"].append(h.row)
    out = list(g.values())
    for e in out:
        e["n_values"] = len(e["values"])
        e["values"] = e["values"][:20]
        e["where"] = e["where"] + (f":{','.join(map(str, e['lines']))}" if e["lines"] else "")
    return sorted(out, key=lambda e: (e["strength"] != "STRONG", e["ack"] is not None, e["source"], e["path"]))


def search(block: Block, root: Path, names_roots=(), branches: bool = True, git: str = "git",
           max_bytes: int = MAX_BYTES, ack_file: Path | None = None, own=()) -> dict:
    if block.lo > block.hi or block.lo < 0 or block.hi - block.lo > 100_000 or block.rmax < 0 or block.step <= 0:
        raise Refused(f"unusable block {block}")
    check_root(root)
    for nr in names_roots:
        check_root(nr)
    acks = load_ack(ack_file, list(own))
    brs = list_branches(root, git) if branches else None          # fail fast (before the slow tree scan)
    stats: dict = {}
    offsets: list = []
    hits = scan_tree(root, block, max_bytes, stats, offsets)
    for nr in names_roots:
        hits += scan_names(Path(nr), block, stats)
    if branches:
        hits += scan_branches(root, block, git, max_bytes, stats, offsets, brs)
    pr2, pr2_hits = pr2_seeds(root, block)
    hits += pr2_hits
    apply_ack(hits, acks)
    groups = group(hits)
    strong = [e for e in groups if e["strength"] == "STRONG" and e["ack"] is None]
    seen_off: dict = {}
    for o in offsets:
        seen_off.setdefault(o["offset"], []).append(o)
    return {
        "tool": "experiments/E9_scored_g4/seed_search.py (G1; PROPOSAL; read-only)",
        "block": {"seeds": [block.lo, block.hi], "offset": block.offset, "step": block.step, "rmax": block.rmax,
                  "draw_images": [{"r": r, "draws": [a, b]} for r, a, b in block.draw_images()]},
        "verdict": "FAIL" if strong else "PASS",
        "rule": "PASS = no STRONG hit (record, trial list, manifest, plan, ledger, record/plan file name, PR2 trial) "
                "outside the acknowledged list; REVIEW hits are read by hand (P-196 method)",
        "never_read": list(FORBIDDEN_REL),
        "pr2": pr2,
        "acknowledged_list": acks,
        "counts": {"strong_unacknowledged": len(strong),
                   "strong_acknowledged": sum(e["strength"] == "STRONG" and e["ack"] is not None for e in groups),
                   "review": sum(e["strength"] == "REVIEW" for e in groups)},
        "strong": strong,
        "acknowledged": [e for e in groups if e["ack"] is not None],
        "review": [e for e in groups if e["strength"] == "REVIEW" and e["ack"] is None],
        "offsets_found": {str(k): v[:10] + ([{"more": len(v) - 10}] if len(v) > 10 else [])
                          for k, v in sorted(seen_off.items())},
        "stats": stats,
    }


def markdown(rep: dict) -> str:
    b = rep["block"]
    lines = [f"# Unused-seed search: seeds {b['seeds'][0]}-{b['seeds'][1]}, draws seed + {b['offset']} + "
             f"{b['step']} r (r <= {b['rmax']})", "", f"**{rep['verdict']}** ({rep['rule']})", "",
             f"Counts: {rep['counts']}", f"PR2 (from {rep['pr2']['file']}): seeds {rep['pr2'].get('seeds')}, "
             f"disjoint {rep['pr2'].get('disjoint_from_block')}", f"Never read: {rep['never_read']}", ""]
    for title, key in (("STRONG, not acknowledged (FAIL)", "strong"), ("Acknowledged", "acknowledged"),
                       ("REVIEW (read by hand)", "review")):
        lines.append(f"## {title}: {len(rep[key])}")
        for e in rep[key]:
            lines.append(f"- {e['where']} [{e['kind']}; {', '.join(e['spaces'])}] values {e['values']}"
                         + (f" (+{e['n_values'] - len(e['values'])})" if e["n_values"] > len(e["values"]) else "")
                         + (f" rows {e['rows']}" if e["rows"] else "") + (f" ack: {e['ack']}" if e["ack"] else ""))
            for x in e["excerpts"][:1]:
                lines.append(f"    {x}")
        lines.append("")
    lines.append(f"## Draw offsets found: {sorted(int(k) for k in rep['offsets_found'])}")
    st = rep["stats"]
    lines.append(f"Stats: tree files {st.get('tree_files')}, branches {len(st.get('branches', []))}, blobs read "
                 f"{st.get('branch_blobs_read')}, binary skipped {st.get('binary_skipped', 0)}, hash substrings "
                 f"skipped {st.get('hash_substrings_skipped', 0)}, oversize not read "
                 f"{len(st.get('oversize_not_read', []))}")
    return "\n".join(lines) + "\n"


def _range(s: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d+)-(\d+)", s.strip())
    if not m:
        raise argparse.ArgumentTypeError(f"{s!r} is not LO-HI")
    return int(m.group(1)), int(m.group(2))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seeds", type=_range, required=True, help="proposed trial-seed block LO-HI")
    ap.add_argument("--offset", type=int, default=500000)
    ap.add_argument("--step", type=int, default=1000)
    ap.add_argument("--rmax", type=int, default=5)
    ap.add_argument("--root", type=Path, default=REPO, help="checkout whose files are read (default this worktree)")
    ap.add_argument("--names-root", type=Path, action="append", default=[], help="other trees: file names only")
    ap.add_argument("--no-branches", action="store_true", help="skip the git branch scan")
    ap.add_argument("--git", default="git")
    ap.add_argument("--ack", type=Path, default=None, help="JSON list of user-approved acknowledged uses")
    ap.add_argument("--own", action="append", default=[], help="glob of the block's own registration artifacts")
    ap.add_argument("--max-bytes", type=int, default=MAX_BYTES)
    ap.add_argument("--out", type=Path, default=None, help="write the JSON report here")
    a = ap.parse_args(argv)
    block = Block(a.seeds[0], a.seeds[1], a.offset, a.step, a.rmax)
    try:
        if a.out is not None:
            check_root(a.out.parent)
        rep = search(block, a.root, a.names_root, not a.no_branches, a.git, a.max_bytes, a.ack, a.own)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    except (OSError, RuntimeError, ValueError) as e:
        print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 3
    print(markdown(rep))
    if a.out is not None:
        a.out.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return 0 if rep["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
