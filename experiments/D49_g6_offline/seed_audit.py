"""D49 backlog 1: seed / draw usage audit (UNSCORED; DRAFT; read-only; no MuJoCo).

Reproduces the method of the P-196 seed audit (``experiments/E9_scored_g4/pilot_r2/README.md`` "Seed audit": file
names of the tree and worktrees, every text file < 3 MB by content as whole-number tokens, every local branch, then the
hits read by hand) as a tool, in three parts:

1. ``inventory``: walk one checkout and extract every seed / draw *mention* with its file:line:
   * file names: plan files ``seq_<draw>.json`` (draw space), record files ``*_s<seed>.*``, ``trace_<seed>_*``,
     ``ep_<seed>.json``, ``seed_<seed>*`` (seed space);
   * JSON / JSONL (< max bytes): values of seed keys (``seed``, ``seeds``, ``trial_seed``, ``seed_ranges``, ...) and
     draw keys (``draw_seed``, ...; ``seed`` inside a plan file ``seq_*.json`` is its draw), ``tid`` strings
     ``..._s<seed>``; the file's role (record, trial list, manifest, plan) comes from its name;
   * text (``.md .py .sh .txt .csv .toml .yml``; ``LEDGER``/``STARTS`` lines): ranges ``a-b`` / ``range(a, b)`` and
     single 4-6 digit tokens on lines with a seed keyword (seed, draw, scramble, bank, block, reserve, SEEDS_OK,
     offset, trial); ``docs/DECISION_LOG.md`` hits carry their row id (P-nnn);
   * draw offsets (``DRAW_OFFSET``, ``s + 500000``, ``--offset 880000`` ...).
   Every mention is then classified against ``REGISTRY`` (the hand-read table: status used / approved-unused /
   reserved, use, source). Strong evidence (records, plans, trial lists, manifests, record file names) outside every
   registry row is listed as UNREGISTERED: it must be read by hand before any block is registered.
2. ``check``: for one proposed block (trial seeds a-b, draw = seed + offset + step * r, r <= rmax) an exhaustive
   whole-number token scan of every text file < max bytes and every file name (as P-196), optionally of every local
   branch through ``git ls-tree`` / ``git cat-file --batch`` (deduplicated blobs, < max bytes), plus the registry.
3. ``free``: aligned blocks inside a window whose seeds AND draw images touch no registry row and no inventory
   mention (any space), i.e. candidates for ``check``.

Hard exclusions (never opened, never listed): any directory named ``logs``, ``experiments/E9_scored_g4/pilot_r2/run``
(the running G4 round-2 pilot; PR2 counts as in use from its committed ``trials.json``), ``.git``, caches, ``.npz``
and ``.gz`` contents (their file names are still read). Not a completeness guarantee: a hit list is read by hand,
as P-196 did.

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D49_g6_offline/seed_audit.py inventory --md OUT.md --json OUT.json
  python experiments/D49_g6_offline/seed_audit.py check --seeds 34000-34999 --offset 700000 --rmax 5 \
      [--git "/mnt/c/Program Files/Git/cmd/git.exe"] [--names-root /mnt/c/dev/OTHER_WORKTREE ...]
  python experiments/D49_g6_offline/seed_audit.py free --window 30000-99999 --size 1000 --offset 700000 --rmax 5
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MAX_BYTES = 3_000_000                       # P-196: "every text file < 3 MB"
TEXT_EXT = {".md", ".py", ".sh", ".txt", ".csv", ".toml", ".yml", ".yaml", ".cfg", ".ini", ".log", ".err", ".tsv"}
JSON_EXT = {".json", ".jsonl"}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "node_modules", ".mypy_cache", "logs"}
FORBIDDEN_REL = ("experiments/E9_scored_g4/pilot_r2/run",)
SELF_PREFIX = "experiments/D49_g6_offline/"
VMIN, VMAX = 1000, 999_999                 # seeds and draws of interest (4-6 digits)
# SEED-1 (2026-12-19): branches that every `check` must have read (fail closed if absent). The G5 lane's branch is
# here because its development block 34700-34739 (a0fad51) was registered there after this tool's first audit and
# was missed. Remote-tracking refs are read too, so a branch pushed from another machine is seen.
REQUIRED_BRANCHES = ("g5-perception-kickoff",)
WINDOWS_GIT = "/mnt/c/Program Files/Git/cmd/git.exe"      # reads worktrees whose .git file holds a Windows path

SEED_KEYS = {"seed", "seeds", "trial_seed", "trial_seeds", "seed0", "scored_seeds", "base_seed", "seed_base",
             "seed_ranges", "tour_seed", "sim_seed", "physics_seed", "stream_seed", "seed_range", "seed_lo",
             "seed_hi", "seed_list"}
DRAW_KEYS = {"draw_seed", "draw_seeds", "draw", "draws", "scramble_seed", "plan_draw", "seq_seed", "draw_range"}
TID_KEYS = {"tid", "trial", "trial_id", "id", "name"}

KEYWORD = re.compile(r"seed|draw|scrambl|SEEDS_OK|\bbank|\bblock|reserv|offset|\btrial|\bheld|\bpool", re.I)
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ][\d:.+Z]+)?")
RANGE = re.compile(r"(?<![\w.])(\d{4,6})\s*(?:-|–|—|\.\.|to)\s*(\d{4,6})(?!\w|\.\d)")
PYRANGE = re.compile(r"range\(\s*(\d{4,6})\s*,\s*(\d{4,6})\s*[,)]")
TOKEN = re.compile(r"(?<![\w.])s?(\d{4,6})(?!\w|\.\d)")
OFFSET = re.compile(r"(?:DRAW_OFFSET\w*\s*[=:]\s*|[+]\s*|--offset[= ]\s*|offset\s*[=:]?\s*)(\d{5,6})(?!\w|\.\d)")
ROW = re.compile(r"^\|\s*(P-\d+)\s*\|")

NAME_PATTERNS = (
    ("plan_filename", "draw", re.compile(r"(?:^|[_/])seq_(\d{4,7})\.json$")),
    ("record_filename", "seed", re.compile(r"(?:^|[_\-])s(\d{4,6})(?=[._\-])")),
    ("record_filename", "seed", re.compile(r"^s(\d{4,6})(?=[._\-])")),
    ("record_filename", "seed", re.compile(r"(?:^|_)trace_(\d{4,6})(?=[._\-])")),
    ("record_filename", "seed", re.compile(r"(?:^|_)ep_(\d{4,6})\.json")),
    ("record_filename", "seed", re.compile(r"(?:^|_)seed_?(\d{4,6})(?=[._\-]|$)")),
)

AMBIGUOUS_KEYS = {"seed", "seeds", "seed0", "base_seed", "seed_base"}
STRONG = {"plan_filename", "record_filename", "json_record", "trial_list", "manifest", "plan_file", "ledger"}


@dataclass
class Hit:
    lo: int
    hi: int
    space: str          # seed | draw | any (ambiguous JSON "seed" key) | text (keyword line) | offset
    kind: str           # plan_filename, record_filename, json_record, trial_list, manifest, plan_file, ledger,
    #                     decision_log, doc, code, offset
    path: str
    line: int
    text: str = ""
    row: str = ""       # DECISION_LOG row id

    def where(self) -> str:
        return f"{self.path}:{self.line}" + (f" ({self.row})" if self.row else "")


# --------------------------------------------------------------------------------------------------------- registry
# Hand-read classification (FACT where the source is a record, plan, trial list or approved DECISION_LOG row;
# INFERENCE otherwise). status: used = a record, plan, trial list or committed offline result uses it;
# approved-unused = a DECISION_LOG approval names it for a use that has not happened (or will not for these numbers);
# reserved = named for a purpose by a guard, pre-registration, draft or proposal, without approval of use.
# space: seed (physics / trial seeds) or draw (offline random_scramble / sampler seeds, derived streams; plan file
# numbers). Both are integers passed to numpy default_rng(int) (cube_logic/scramble.py:17, g6/cube.py:44,
# E8_scored_g2/trials.py:55,62, D24 stress_map.py:38), so collision checks compare every number with both spaces.
# (The G4 executor's own generators use list entropy, e.g. default_rng([seed, 2602]) in D26 handoff.py:294, and
# cannot equal an integer seed: INFERENCE, as the G3 pre-registration notes for its list streams.)
@dataclass(frozen=True)
class Entry:
    lo: int
    hi: int
    space: str
    status: str
    use: str
    source: str
    block: str = ""     # D53 F-1: rows that register one G6 block (its seed row and its draw-image rows) share a tag
    #                     starting with G6_BLOCK_PREFIX; a list over that block is checked against every OTHER row


G6_BLOCK_PREFIX = "G6-"
# Draft v3.1 §10 item 1: the status of these rows is final. It says who holds the numbers, not that a run may use them. A run is opened by its
# decision-log row and, if registered, by the list named by its SHA-256. So no edit here is needed at the freeze; one would change the pinned code
# and void the preparation solves.
G6_HELD = ("G6 block 52000-52999 (G-7, P-215: draw = seed + 700000 + 1000 r, r <= 5): {}. Held for G6; this status is not edited at the freeze, and "
           "it approves no run; scrambles unseen until a run is approved")


def _g6_block(lo: int, hi: int, tag: str, what: str) -> tuple:
    src = "P-215 (G-7); draft v2 §3.4; draft v3.1 V3-10"
    return (Entry(lo, hi, "seed", "reserved", G6_HELD.format(what), src, block=tag),
            *(Entry(lo + 700000 + 1000 * r, hi + 700000 + 1000 * r, "draw", "reserved", f"r = {r} images; " + G6_HELD.format(what), src, block=tag)
              for r in range(6)))


REGISTRY: tuple[Entry, ...] = (
    # ---- simulation / trial seeds
    Entry(1000, 3999, "seed", "used", "G1 M1-M2 scored / pilot (E1, E2; 1400-1419 P-33)", "cube_physics/scored.py; P-17, P-33"),
    Entry(4300, 4499, "seed", "used", "D7 touch-up records (s4302, s4401)", "D7_touchup/results; D7_touchup/run_touchup.py:136"),
    Entry(5100, 5299, "seed", "used", "D8 stage-1 alignment runs (5100-5232)", "D8_alignment/d8_1b_stage1.py:19,80; D8_alignment/results/stage1*"),
    Entry(6000, 6999, "seed", "used", "G1 M4 (scored 6000-6655; bases 6550, 6640)", "E4_scored_m4/run.py; P-23, P-32, P-37"),
    Entry(7000, 9999, "seed", "used", "G1 rehearsals / M4-M5 dev (7000-7999, 8000-8655, 9000-9655, 9800-9803)", "P-24..P-30"),
    Entry(10000, 10999, "seed", "used", "G1 M5 scored (trial seed = random_scramble draw)", "E5_scored_m5/run.py; P-31, P-34, P-53"),
    Entry(10000, 21003, "seed", "used", "G1-era start seeds (blanket used range; incl. E5 smoke 11000-11007 / 11051-11060, D16 21000-21003)", "PHASE_3_G3_PREREGISTRATION.md:519; PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md; E5 smoke MANIFEST.json"),
    Entry(14000, 14019, "seed", "used", "G1", "P-54, P-55"),
    Entry(16000, 16999, "seed", "used", "G1 ER7 / ER9", "ER7 er7_run.py; ER9 er9g_run.py; P-61..P-74"),
    Entry(17000, 17999, "seed", "used", "G1 M6 scored; M7 17700-17739", "E6_scored_m6/run.py; P-66..P-92"),
    Entry(18000, 18099, "seed", "used", "G1 M7", "E7_scored_m7/run.py; P-86"),
    Entry(19000, 19655, "seed", "used", "G1 D15 / M7", "D15_rounded_edges/r4_run.py; P-86"),
    Entry(28100, 28150, "seed", "used", "G4 development: D26 steps 1-3, 3c, faults, fault pilot, D10 pilot", "P-174..P-193; pilot_r2 README seed audit"),
    Entry(28151, 28160, "seed", "used", "G4 round-2 pilot PR2 (committed trials.json; running)", "P-196, P-199, P-200; pilot_r2/trials.json"),
    Entry(28161, 28162, "seed", "approved-unused", "PR2 E_z top-up seeds: compiled, not added (21 E_z >= 15)", "P-196; pilot_r2 README"),
    Entry(28163, 28172, "seed", "approved-unused", "G4 round 3 (R3) tours, approved in principle (P-208 (2)); inside SEEDS_OK; G6 uses none of 28151-28199 (g6_exec.G4_RESERVED_SEEDS)", "P-196, P-208; G4 round-3 proposal rev 2 (g4-pr2-rca d028661) §(c)"),
    Entry(28173, 28199, "seed", "reserved", "unassigned G4 reserve (any use needs its own row); inside SEEDS_OK; G6 uses none of it (g6_exec.G4_RESERVED_SEEDS)", "P-196; G4 round-3 proposal rev 2 (g4-pr2-rca d028661) §(c) P-NEW-S"),
    Entry(29000, 29999, "seed", "used", "G2 smoke/pilot 29100-29699; D24 29454+, 29700-29779; D27 29800-29809; G4 handoff dev 29810-29899; G3 unit tests 29900-29999", "E8_scored_g2/run.py; D24 stress_map.py; P-116..P-180"),
    Entry(30000, 30999, "seed", "used", "G2 scored", "E8_scored_g2/run.py; P-116, P-141"),
    Entry(31000, 31999, "seed", "reserved", "G2-B1c scored battery 31000-31709 (draft; G3 closed neutral P-166)", "PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md:45,212"),
    Entry(4700, 4748, "seed", "used", "G5 D47 harness generators default_rng(4700) / (4747) / (4748) (crosscheck_legality, evaluate_step4/5; harness only)", "g5-perception-kickoff: D47 crosscheck_legality.py:57, evaluate_step4.py:144, evaluate_step5.py:89"),
    Entry(34700, 34739, "seed", "used", "G5 development (D47 step 9 battery; state i = random_scramble(25, 34700 + i); 22 states 34700-34721 rendered)", "g5-perception-kickoff a0fad51 (block), a06d3cd (renders); D47 step9_manifest.json, render_step9.py:69"),
    Entry(33000, 33999, "seed", "approved-unused", "G4 scored block (clean 33000-33019, faults 33500-33509)", "criteria.py SCORED_SEED_RANGE; P-183 D3, P-187 #12"),
    Entry(38000, 38009, "seed", "used", "S0 offline planning only: synthetic trial seeds of the D49 S0 dry run and of the two long S1 compile plans (never simulated; never a G6 trial seed)", "D49 s0_dryrun/summary.json"),
    Entry(52000, 52099, "seed", "reserved", "G6 development sub-block of the G6 block 52000-52999 (G-7, P-215: draw offset 700000, r <= 5; first G6-runner runs, option (iii), via runner_seeds after the G4 sign-off; S1 pilot Part 2 = 52000-52002); status reserved as P-215 states: nothing runs under G6 before a G4 pass and freeze", "P-215 (G-7); G6_RECOMMENDATIONS_2026-12-22.md G-7; S1_PILOT_PLAN.md §1; D53 T-5", block="G6-dev-52000"),
    Entry(40000, 49999, "seed", "reserved", "G3 evaluation banks V/H/N/neg/OOD and reserve", "G3 prereg §3.3; P-159..P-166"),
    Entry(50000, 50999, "seed", "used", "G3 development pilots (ep_5xxxx)", "G3 prereg; P-150..P-166"),
    Entry(100000, 189999, "seed", "reserved", "G3 scored training starts (pre-screened once, P-151)", "PHASE_3_G3_PREREGISTRATION.md §3.3; P-151"),
    Entry(190000, 190999, "seed", "reserved", "G3 B0 prefill", "PHASE_3_G3_PREREGISTRATION.md §3.3"),
    Entry(200000, 209999, "seed", "reserved", "G3 pilot training starts (SEED_BLOCKS pilot_train; pilot branches not inspected)", "PHASE_3_G3_PREREGISTRATION.md §3.3; P-151"),
    Entry(428145, 428150, "seed", "reserved", "D49 fake-executor test seeds (D10 seeds + 400000; never simulated)", "test_d49_exec.py:21"),
    # ---- offline symbolic draws
    Entry(10000, 10999, "draw", "used", "M5 random_scramble(20, trial seed)", "E5_scored_m5/run.py"),
    Entry(17000, 17999, "draw", "used", "M6 random_scramble(20, trial seed)", "E6_scored_m6/analyze.py"),
    Entry(29800, 29809, "draw", "used", "D27 random_scramble(25, 29800 + k)", "D27_colour_reader/selftest.py"),
    Entry(34700, 34739, "draw", "used", "G5 development: random_scramble(25, seed) of the D47 step-9 block", "g5-perception-kickoff a0fad51; render_step9.py:197"),
    Entry(178000, 178999, "draw", "used", "D28 planner / compile_batch / coverage default --seed0 178000", "planner.py; compile_batch.py"),
    Entry(528100, 528150, "draw", "used", "G4 dev draws (seed + 500000); D10 528145-528150", "P-183; pilot_r2 README"),
    Entry(528151, 528162, "draw", "used", "PR2 plans (528161-528162 compiled, unused)", "P-196; results/compiled/pilot_r2"),
    Entry(528163, 528172, "draw", "approved-unused", "G4 round-3 plan draws (seed + 500000 of 28163-28172, P-208 (2))", "P-196, P-208; G4 round-3 proposal rev 2 (g4-pr2-rca d028661) §(c)"),
    Entry(528173, 528199, "draw", "reserved", "images of the G4 reserve 28173-28199 (G6 uses none)", "P-196; G4 round-3 proposal rev 2 (g4-pr2-rca d028661) §(c) P-NEW-S"),
    Entry(529151, 529199, "draw", "approved-unused", "r = 1 images of the P-196 seeds", "P-196"),
    Entry(529000, 530999, "draw", "used", "G2-4 random-sequence streams default_rng(seed + 500000) of G2 seeds 29000-30999", "E8_scored_g2/trials.py:62; PHASE_3_G3_PREREGISTRATION.md:525"),
    Entry(529100, 529150, "draw", "reserved", "r = 1 images of G4 dev seeds (fault-smoke replacement 529139)", "E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py:186"),
    Entry(529875, 529899, "draw", "used", "G4 dev seeds 29875-29899 + 500000", "P-183"),
    Entry(530000, 530999, "draw", "used", "G2-era draws near 5303xx (530320-530339); r = 2 images of 28xxx", "pilot_r2 README"),
    Entry(533000, 538999, "draw", "approved-unused", "G4 scored draws s + 500000 + 1000 r (r <= 5); 533000-533999 also D28-D39 coverage (used offline)", "criteria.py; P-183"),
    Entry(600000, 602999, "draw", "used", "D29 / G6 draft solver tests, batches, planner draws", "PHASE_6_G6_PLAN_DRAFT.md §10"),
    Entry(610000, 610039, "draw", "used", "D30 dev pools (also D34, D35, D37)", "D30_g6_edge_value/README.md"),
    Entry(620000, 620039, "draw", "used", "D30 held-out pools (also D35, D37)", "D30_g6_edge_value/README.md"),
    Entry(699000, 699004, "draw", "used", "G6 draft smoke probes", "PHASE_6_G6_PLAN_DRAFT.md §10"),
    Entry(531000, 531999, "draw", "reserved", "G2-B1c +500000 streams (531320-531339)", "PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md:212"),
    Entry(729700, 729779, "draw", "used", "D24 physics stream default_rng(seed + 700000), seeds 29700-29779", "D24_b0_stress_map/stress_map.py:38"),
    Entry(829700, 829779, "draw", "used", "D24 physics stream default_rng(s + 800000)", "D24_b0_stress_map/stress_map.py:57,87"),
    Entry(880000, 880999, "draw", "used", "D49 unit tests and probes (symbolic only)", "D49 README"),
    Entry(885000, 885999, "draw", "used", "D49 step-limited solver: offline study, tests and review (choice K; symbolic only; no list may use them)", "D49 READING_SOLVER_2026-12-24.md section 4"),
    Entry(886000, 886099, "draw", "used", "D61 long robot plans from a camera reading (branch g5-plan-from-camera 2dd6af97; symbolic only; no list may use them)", "D61_g6_long_plans/README.md"),
    Entry(938000, 938009, "draw", "used", "S0 offline planning only: random_scramble(10, draw) of the D49 S0 dry run (scrambles seen; never a G6 trial draw)", "D49 s0_dryrun/specs"),
    *(Entry(752000 + 1000 * r, 752099 + 1000 * r, "draw", "reserved", f"r = {r} images of the G6 development sub-block 52000-52099 (G-7, P-215: draw = seed + 700000 + 1000 r; random_scramble(L, draw), L = 10 for S1 Part 2 (S1-1); scrambles unseen until a run is approved)", "P-215 (G-7); G6_RECOMMENDATIONS_2026-12-22.md G-7; D53 T-5", block="G6-dev-52000") for r in range(6)),
    *_g6_block(52100, 52199, "G6-pilot-52100", "more preparation solves"),
    *_g6_block(52200, 52999, "G6-registered-52200", "registered solves of stages S and R"),
    Entry(900000, 900399, "draw", "used", "G6 draft smoke probes; facelet-test draws", "G6 draft §10; ROADMAP brief #35"),
)


def registry_rows(lo: int, hi: int, space: str | None = None) -> list[Entry]:
    return [e for e in REGISTRY if e.lo <= hi and lo <= e.hi and (space is None or space in ("text", "any") or e.space == space)]


def own_block_tags(trial_seed: int | None) -> set[str]:
    """D53 F-1: the tags of the registered G6 blocks whose SEED row contains ``trial_seed``. A G6 list's draws fall,
    by construction, in the draw-image rows of its own registered block; those rows (same tag) are the list's own
    registration, not a collision. Rows without a G6 tag, and rows of any other block, still collide."""
    if not isinstance(trial_seed, int) or isinstance(trial_seed, bool):
        return set()
    return {e.block for e in REGISTRY if e.block.startswith(G6_BLOCK_PREFIX) and e.space == "seed"
            and e.lo <= trial_seed <= e.hi}


def is_own_row(e: Entry, own_tags: set[str]) -> bool:
    return bool(e.block) and e.block in own_tags


# ------------------------------------------------------------------------------------------------------------ walk
def _forbidden(rel: str) -> bool:
    parts = rel.split("/")
    if any(p in SKIP_DIRS for p in parts):
        return True
    return any(rel == f or rel.startswith(f + "/") for f in FORBIDDEN_REL)


def walk(root: Path):
    """Yield (rel posix path, absolute path) for every file under root, never entering an excluded directory."""
    root = Path(root)
    for dp, dns, fns in os.walk(root):
        rel_dp = Path(dp).relative_to(root).as_posix()
        rel_dp = "" if rel_dp == "." else rel_dp
        keep = []
        for d in dns:
            rd = f"{rel_dp}/{d}" if rel_dp else d
            if not _forbidden(rd):
                keep.append(d)
        dns[:] = sorted(keep)
        for f in sorted(fns):
            rf = f"{rel_dp}/{f}" if rel_dp else f
            if not _forbidden(rf):
                yield rf, Path(dp) / f


def _in(v: int) -> bool:
    return VMIN <= v <= VMAX


def _role(rel: str) -> str:
    name = rel.rsplit("/", 1)[-1].lower()
    if re.search(r"(^|_)seq_\d+\.json$", name):
        return "plan_file"
    if "trial" in name:
        return "trial_list"
    if "manifest" in name:
        return "manifest"
    return "json_record"


def name_hits(rel: str) -> list[Hit]:
    out = []
    name = rel.rsplit("/", 1)[-1]
    seen = set()
    for kind, space, pat in NAME_PATTERNS:
        for m in pat.finditer(name):
            v = int(m.group(1))
            if _in(v) and (space, v) not in seen:
                seen.add((space, v))
                out.append(Hit(v, v, space, kind, rel, 0, name))
    return out


def _ints(x) -> list[tuple[int, int]]:
    """Seed values in a JSON value: int, list of ints, list of [lo, hi] pairs, 'a-b' strings."""
    if isinstance(x, bool):
        return []
    if isinstance(x, int):
        return [(x, x)]
    if isinstance(x, str):
        m = re.fullmatch(r"\s*(\d+)\s*(?:-|\.\.)\s*(\d+)\s*", x)
        if m:
            return [(int(m.group(1)), int(m.group(2)))]
        return [(int(x), int(x))] if x.isdigit() else []
    if isinstance(x, (list, tuple)):
        if len(x) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in x) and x[1] - x[0] > 1:
            return [(x[0], x[1])]                               # a [lo, hi] pair (seed_ranges)
        out = []
        for v in x:
            out.extend(_ints(v))
        return out
    return []


def _line_of(lines: list[str], key: str, value: int, cache: dict) -> int:
    k = (key, value)
    if k in cache:
        return cache[k]
    sv, sk = str(value), f'"{key}"'
    ln = 0
    for i, s in enumerate(lines, 1):
        if sk in s and sv in s:
            ln = i
            break
    if not ln:
        for i, s in enumerate(lines, 1):
            if re.search(rf"(?<![\w.]){sv}(?!\w|\.\d)", s):
                ln = i
                break
    cache[k] = ln
    return ln


def json_hits(rel: str, text: str) -> list[Hit]:
    role = _role(rel)
    lines = text.splitlines()
    cache: dict = {}
    out = []
    docs = []
    if rel.endswith(".jsonl"):
        for i, s in enumerate(lines, 1):
            try:
                docs.append((json.loads(s), i))
            except ValueError:
                pass
    else:
        try:
            docs.append((json.loads(text), None))
        except ValueError:
            return text_hits(rel, text, "doc")
    seen = set()

    def add(lo, hi, space, key, line_hint):
        if not (_in(lo) and _in(hi)) or hi < lo:
            return
        k = (lo, hi, space)
        if k in seen:
            return
        seen.add(k)
        ln = line_hint or _line_of(lines, key, lo, cache)
        out.append(Hit(lo, hi, space, role, rel, ln, f"{key}"))

    def rec(node, hint):
        if isinstance(node, dict):
            for k, v in node.items():
                kl = str(k).lower()
                if kl in SEED_KEYS:
                    if role == "plan_file" and kl == "seed":
                        space = "draw"           # compile_batch meta.seed = the draw
                    elif role == "json_record" and kl in AMBIGUOUS_KEYS:
                        space = "any"            # offline results store draws under "seed" too (D29, D30, D28)
                    else:
                        space = "seed"
                    for lo, hi in _ints(v):
                        add(lo, hi, space, k, hint)
                elif kl in DRAW_KEYS:
                    for lo, hi in _ints(v):
                        add(lo, hi, "draw", k, hint)
                elif kl in TID_KEYS and isinstance(v, str):
                    m = re.search(r"(?:^|_)s(\d{4,6})$", v)
                    if m:
                        add(int(m.group(1)), int(m.group(1)), "seed", k, hint)
                if isinstance(v, (dict, list)):
                    rec(v, hint)
        elif isinstance(node, list):
            for v in node:
                if isinstance(v, (dict, list)):
                    rec(v, hint)

    for d, hint in docs:
        rec(d, hint)
    return out


def text_hits(rel: str, text: str, kind: str | None = None) -> list[Hit]:
    """Keyword-guided ranges and tokens. LEDGER / STARTS lines: tid tokens s<seed> (kind ledger)."""
    name = rel.rsplit("/", 1)[-1]
    if kind is None:
        if rel.endswith("docs/DECISION_LOG.md") or rel == "docs/DECISION_LOG.md":
            kind = "decision_log"
        elif name.startswith(("LEDGER", "STARTS")):
            kind = "ledger"
        elif rel.endswith((".py", ".sh")):
            kind = "code"
        else:
            kind = "doc"
    out = []
    row = ""
    for i, raw in enumerate(text.splitlines(), 1):
        if kind == "decision_log":
            m = ROW.match(raw)
            if m:
                row = m.group(1)
        if kind == "ledger":
            for m in re.finditer(r"(?:^|[_\"])s(\d{4,6})(?=[\"_.])", raw):
                v = int(m.group(1))
                if _in(v):
                    out.append(Hit(v, v, "seed", "ledger", rel, i, raw[:120].strip(), row))
            continue
        if not KEYWORD.search(raw):
            continue
        s = DATE.sub(" ", raw)
        spans = []
        for pat in (RANGE, PYRANGE):
            for m in pat.finditer(s):
                lo, hi = int(m.group(1)), int(m.group(2))
                if pat is PYRANGE:
                    hi -= 1
                if _in(lo) and _in(hi) and lo <= hi and hi - lo <= 200_000:
                    out.append(Hit(lo, hi, "text", kind, rel, i, raw.strip()[:160], row))
                    spans.append(m.span())
        for m in TOKEN.finditer(s):
            if any(a <= m.start() < b for a, b in spans):
                continue
            v = int(m.group(1))
            if _in(v):
                out.append(Hit(v, v, "text", kind, rel, i, raw.strip()[:160], row))
        for m in OFFSET.finditer(s):
            v = int(m.group(1))
            if v % 10_000 == 0 and v >= 100_000:
                out.append(Hit(v, v, "offset", "offset", rel, i, raw.strip()[:160], row))
    return out


def _read_text(p: Path, max_bytes: int) -> str | None:
    try:
        if p.stat().st_size > max_bytes:
            return None
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def inventory(root: Path, max_bytes: int = MAX_BYTES) -> dict:
    hits: list[Hit] = []
    stats = {"files": 0, "content_scanned": 0, "content_skipped_size": 0, "binary_names_only": 0}
    skipped_big = []
    for rel, p in walk(root):
        stats["files"] += 1
        hits.extend(name_hits(rel))
        ext = p.suffix.lower()
        if ext in JSON_EXT or ext in TEXT_EXT or p.name.startswith(("LEDGER", "STARTS")):
            t = _read_text(p, max_bytes)
            if t is None:
                stats["content_skipped_size"] += 1
                skipped_big.append(rel)
                continue
            stats["content_scanned"] += 1
            hits.extend(json_hits(rel, t) if ext in JSON_EXT else text_hits(rel, t))
        else:
            stats["binary_names_only"] += 1
    return {"root": str(root), "max_bytes": max_bytes, "stats": stats, "skipped_big": skipped_big, "hits": hits}


# -------------------------------------------------------------------------------------------------------- classify
def classify(hits: list[Hit]) -> dict:
    """Attach hits to registry rows; strong hits outside every row of their space are UNREGISTERED."""
    rows = {i: {"entry": asdict(e), "strong": 0, "text": 0, "decision_log": [], "examples": []}
            for i, e in enumerate(REGISTRY)}
    unregistered_strong: list[Hit] = []
    unclassified_text: list[Hit] = []
    offsets: dict[int, list[str]] = {}
    for h in hits:
        if h.space == "offset":
            offsets.setdefault(h.lo, []).append(h.where())
            continue
        matched = [i for i, e in enumerate(REGISTRY) if e.lo <= h.hi and h.lo <= e.hi and
                   (h.space in ("text", "any") or h.space == e.space)]
        if not matched:
            (unregistered_strong if h.kind in STRONG else unclassified_text).append(h)
            continue
        for i in matched:
            r = rows[i]
            if h.kind in STRONG:
                r["strong"] += 1
                if len(r["examples"]) < 3:
                    r["examples"].append(h.where())
            else:
                r["text"] += 1
                if h.kind == "decision_log" and h.row and h.row not in r["decision_log"]:
                    r["decision_log"].append(h.row)
    return {"rows": list(rows.values()), "unregistered_strong": merge(unregistered_strong),
            "unclassified_text": merge(unclassified_text), "offsets": offsets}


def merge(hits: list[Hit], gap: int = 0) -> list[dict]:
    """Merge hits of one space into intervals (adjacent within ``gap``) with their sources."""
    out = []
    for space in sorted({h.space for h in hits}):
        hs = sorted((h for h in hits if h.space == space), key=lambda h: (h.lo, h.hi))
        cur = None
        for h in hs:
            if cur and h.lo <= cur["hi"] + 1 + gap:
                cur["hi"] = max(cur["hi"], h.hi)
                cur["n"] += 1
                if len(cur["sources"]) < 4 and h.where() not in cur["sources"]:
                    cur["sources"].append(h.where())
                cur["kinds"].add(h.kind)
            else:
                if cur:
                    out.append(cur)
                cur = {"lo": h.lo, "hi": h.hi, "space": space, "n": 1, "sources": [h.where()], "kinds": {h.kind}}
        if cur:
            out.append(cur)
    for c in out:
        c["kinds"] = sorted(c["kinds"])
    return out


# ----------------------------------------------------------------------------------------------------------- check
@dataclass
class Block:
    seed_lo: int
    seed_hi: int
    offset: int
    step: int = 1000
    rmax: int = 5

    def draw_ranges(self) -> list[tuple[int, int]]:
        return [(self.seed_lo + self.offset + self.step * r, self.seed_hi + self.offset + self.step * r)
                for r in range(self.rmax + 1)]

    def draw_span(self) -> tuple[int, int]:
        rs = self.draw_ranges()
        return rs[0][0], rs[-1][1]

    def contains_seed(self, v: int) -> bool:
        return self.seed_lo <= v <= self.seed_hi

    def contains_draw(self, v: int) -> bool:
        return any(lo <= v <= hi for lo, hi in self.draw_ranges())


def range_regex(lo: int, hi: int) -> str:
    """An ERE alternation matching exactly the decimal integers lo..hi (no sign, no leading zeros)."""
    if lo > hi:
        raise ValueError("lo > hi")
    parts = []

    def split(a: int, b: int):
        sa, sb = str(a), str(b)
        if len(sa) != len(sb):
            split(a, 10 ** len(sa) - 1)
            split(10 ** len(sa), b)
            return
        if sa == sb:
            parts.append(sa)
            return
        n = len(sa)
        i = 0
        while i < n and sa[i] == sb[i]:
            i += 1
        pre = sa[:i]
        rest = n - i - 1
        if sa[i + 1:] == "0" * rest and sb[i + 1:] == "9" * rest:
            parts.append(pre + (f"[{sa[i]}-{sb[i]}]" if sa[i] != sb[i] else sa[i]) + "[0-9]" * rest)
            return
        lo_end = int(pre + sa[i] + "9" * rest)
        split(a, lo_end)
        if int(sa[i]) + 1 <= int(sb[i]) - 1:
            parts.append(pre + f"[{int(sa[i]) + 1}-{int(sb[i]) - 1}]" + "[0-9]" * rest)
        split(int(pre + sb[i] + "0" * rest), b)

    split(lo, hi)
    return "(" + "|".join(parts) + ")"


# A whole-number token: not inside a longer alphanumeric run (so SHA-256 / hex substrings such as "...ca34904c1..."
# are not tokens: the 2026-12-19 run found 90+ such false hits), except the record-name prefix "s" ("s34000",
# "rest_s34000"); never the fractional part of a decimal.
BLOCK_TOKEN = re.compile(r"(?:(?<![0-9A-Za-z.])|(?<=[^0-9A-Za-z.]s)|(?<=^s))(\d{4,7})(?![0-9A-Za-z]|\.\d)")


def _block_tokens(text: str, block: Block):
    """(line, value, which) for every whole-number token of the block's seeds or draw images in a text."""
    out = []
    for i, s in enumerate(text.splitlines(), 1):
        for m in BLOCK_TOKEN.finditer(s):
            v = int(m.group(1))
            if block.contains_seed(v):
                out.append((i, v, "seed", s.strip()[:160]))
            elif block.contains_draw(v):
                out.append((i, v, "draw", s.strip()[:160]))
    return out


def check_block(root: Path, block: Block, max_bytes: int = MAX_BYTES, names_roots=(), git: str | None = None,
                inv: dict | None = None, require_branches: bool = False, own_block: str | None = None) -> dict:
    """Exhaustive token scan for one block (P-196 method) + registry + inventory overlap. With require_branches (the
    CLI default; SEED-1), a result is clean only if every branch was scanned and every REQUIRED_BRANCHES ref found.
    ``own_block`` (D53 F-1): the G6 tag of the block being checked once it is registered; registry rows with that tag
    are listed under ``own_registry`` and do not count against the block (every other row still does)."""
    if own_block is not None and not own_block.startswith(G6_BLOCK_PREFIX):
        raise ValueError(f"own_block must be a G6 block tag starting with {G6_BLOCK_PREFIX!r}")
    reg, own_reg = [], []
    for e in REGISTRY:
        # both spaces against both: every number is a default_rng(int) seed in one shared integer namespace
        dest = own_reg if own_block is not None and e.block == own_block else reg
        if e.lo <= block.seed_hi and block.seed_lo <= e.hi:
            dest.append({**asdict(e), "hit_by": "block seeds"})
        if any(e.lo <= hi and lo <= e.hi for lo, hi in block.draw_ranges()):
            dest.append({**asdict(e), "hit_by": "block draws"})
    tree_hits = []
    n_files = 0
    for rel, p in walk(root):
        n_files += 1
        for h in name_hits(rel):
            if block.contains_seed(h.lo) or block.contains_draw(h.lo):
                tree_hits.append({"where": f"{rel}:0", "value": h.lo, "which": "name", "text": h.text})
        nm = rel.rsplit("/", 1)[-1]
        for m in re.finditer(r"(?<!\d)(\d{4,7})(?!\d)", nm):
            v = int(m.group(1))
            if (block.contains_seed(v) or block.contains_draw(v)) and not any(
                    t["where"] == f"{rel}:0" and t["value"] == v for t in tree_hits):
                tree_hits.append({"where": f"{rel}:0", "value": v, "which": "name", "text": nm})
        if p.suffix.lower() in (".npz", ".gz", ".png", ".gif", ".mp4", ".pdf", ".jpg", ".zip", ".pkl", ".pt"):
            continue
        t = _read_text(p, max_bytes)
        if t is None or "\x00" in t[:4096]:
            continue
        for ln, v, which, s in _block_tokens(t, block):
            tree_hits.append({"where": f"{rel}:{ln}", "value": v, "which": which, "text": s})
    names = []
    for nr in names_roots:
        for rel, _ in walk(Path(nr)):
            nm = rel.rsplit("/", 1)[-1]
            for m in re.finditer(r"(?<!\d)(\d{4,7})(?!\d)", nm):
                v = int(m.group(1))
                if block.contains_seed(v) or block.contains_draw(v):
                    names.append({"where": f"{nr}/{rel}", "value": v})
    branches = branch_scan(root, block, git, max_bytes) if git else None
    inv_overlap = []
    if inv is not None:
        for h in inv["hits"]:
            if h.space == "offset":
                continue
            if (h.lo <= block.seed_hi and block.seed_lo <= h.hi) or \
               any(h.lo <= hi and lo <= h.hi for lo, hi in block.draw_ranges()):
                inv_overlap.append(h.where())
    # Mentions inside this folder are the D49 proposals themselves (outline, README, tests of this tool): listed
    # separately, read by hand, and not counted against the block.
    def own(w: str) -> bool:
        return SELF_PREFIX in w

    self_hits = [h for h in tree_hits if own(h["where"])] + [{"where": w} for w in inv_overlap if own(w)]
    tree_hits = [h for h in tree_hits if not own(h["where"])]
    inv_overlap = [w for w in inv_overlap if not own(w)]
    if branches:
        branches["self_hits"] = [h for h in branches["hits"] + branches["name_hits"] if own(h["where"])]
        branches["hits"] = [h for h in branches["hits"] if not own(h["where"])]
        branches["name_hits"] = [h for h in branches["name_hits"] if not own(h["where"])]
    return {"block": asdict(block), "draw_ranges": block.draw_ranges(), "registry": reg, "own_registry": own_reg,
            "own_block": own_block, "files_scanned": n_files,
            "tree_hits": tree_hits, "name_hits_other_roots": names, "branches": branches,
            "inventory_overlap": inv_overlap, "self_hits": self_hits, "branches_scanned": branches is not None,
            "clean": not reg and not tree_hits and not names and not (branches or {}).get("hits")
            and not (branches or {}).get("name_hits") and not inv_overlap
            and not (require_branches and (branches is None or branches["missing_required"]))}


def _git_runner(root: Path, git: str):
    def run(*args, inp=None):
        return subprocess.run([git, *args], cwd=str(root), input=inp, capture_output=True, check=True).stdout
    return run


def list_branches(root: Path, git: str) -> tuple[list[str], list[str]]:
    """Local branches and remote-tracking refs (SEED-1), one ref per distinct commit (local first), and the
    REQUIRED_BRANCHES found under neither refs/heads/<b> nor refs/remotes/*/<b>."""
    run = _git_runner(root, git)
    rows = run("for-each-ref", "--format=%(objectname) %(refname)", "refs/heads", "refs/remotes").decode().split("\n")
    seen, out, names = set(), [], set()
    for row in rows:
        if not row.strip():
            continue
        sha, ref = row.split(" ", 1)
        if ref.endswith("/HEAD"):
            continue
        short = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ref[len("refs/remotes/"):]
        names.add(short.split("/", 1)[1] if ref.startswith("refs/remotes/") and "/" in short else short)
        if sha not in seen:
            seen.add(sha)
            out.append(short)
    return out, [b for b in REQUIRED_BRANCHES if b not in names]


def _branch_blobs(root: Path, git: str, max_bytes: int, branches: list[str], on_name=None) -> dict[str, list[str]]:
    run = _git_runner(root, git)
    blobs: dict[str, list[str]] = {}
    for b in branches:
        for line in run("ls-tree", "-r", "-l", "-z", b).split(b"\0"):
            if not line:
                continue
            meta, path = line.split(b"\t", 1)
            mode, typ, sha, size = meta.split()
            path = path.decode("utf-8", "replace")
            if typ != b"blob" or _forbidden(path):
                continue
            if on_name:
                on_name(b, path)
            if size == b"-" or int(size) > max_bytes or Path(path).suffix.lower() in (".npz", ".gz", ".png", ".gif"):
                continue
            blobs.setdefault(sha.decode(), []).append(f"{b}:{path}")
    return blobs


def _cat_blobs(root: Path, git: str, shas: list[str]):
    run = _git_runner(root, git)
    CH = 2000
    for k in range(0, len(shas), CH):
        chunk = shas[k:k + CH]
        out = run("cat-file", "--batch", inp=("\n".join(chunk) + "\n").encode())
        pos = 0
        for sha in chunk:
            nl = out.index(b"\n", pos)
            size = int(out[pos:nl].split()[2])
            data = out[nl + 1:nl + 1 + size]
            pos = nl + 1 + size + 1
            if b"\x00" not in data[:4096]:
                yield sha, data.decode("utf-8", "replace")


def branch_inventory(root: Path, git: str, max_bytes: int = MAX_BYTES) -> list[Hit]:
    """SEED-1: the inventory extraction (file names, JSON seed / draw keys, keyword-line ranges and tokens) applied to
    every branch and remote-tracking ref (deduplicated blobs), so `free` sees blocks used on any branch. Each Hit's
    text starts with "[branch]"."""
    branches, _ = list_branches(root, git)
    hits: list[Hit] = []

    def on_name(b, path):
        for h in name_hits(path):
            h.text = f"[{b}] {h.text}"
            hits.append(h)
    blobs = _branch_blobs(root, git, max_bytes, branches, on_name)
    for sha, text in _cat_blobs(root, git, sorted(blobs)):
        b, _, path = blobs[sha][0].partition(":")
        ext = Path(path).suffix.lower()
        if not (ext in JSON_EXT or ext in TEXT_EXT or path.rsplit("/", 1)[-1].startswith(("LEDGER", "STARTS"))):
            continue
        for h in (json_hits(path, text) if ext in JSON_EXT else text_hits(path, text)):
            h.text = f"[{b}] {h.text}"
            hits.append(h)
    return hits


def branch_scan(root: Path, block: Block, git: str, max_bytes: int = MAX_BYTES) -> dict:
    """Every local branch and remote-tracking ref (SEED-1): file names (ls-tree) and, for blobs < max_bytes,
    whole-number tokens (cat-file --batch); identical blobs are read once. Paths under the hard exclusions are never
    read. ``missing_required``: REQUIRED_BRANCHES not found (a check is then not clean)."""
    run = _git_runner(root, git)
    branches, missing = list_branches(root, git)
    blobs: dict[str, list[str]] = {}
    name_hits_ = []
    for b in branches:
        for line in run("ls-tree", "-r", "-l", "-z", b).split(b"\0"):
            if not line:
                continue
            meta, path = line.split(b"\t", 1)
            mode, typ, sha, size = meta.split()
            path = path.decode("utf-8", "replace")
            if typ != b"blob" or _forbidden(path):
                continue
            nm = path.rsplit("/", 1)[-1]
            for m in re.finditer(r"(?<!\d)(\d{4,7})(?!\d)", nm):
                v = int(m.group(1))
                if block.contains_seed(v) or block.contains_draw(v):
                    name_hits_.append({"where": f"{b}:{path}", "value": v})
            if size == b"-" or int(size) > max_bytes or Path(path).suffix.lower() in (".npz", ".gz", ".png", ".gif"):
                continue
            blobs.setdefault(sha.decode(), []).append(f"{b}:{path}")
    hits = []
    shas = sorted(blobs)
    CH = 2000
    for k in range(0, len(shas), CH):
        chunk = shas[k:k + CH]
        out = run("cat-file", "--batch", inp=("\n".join(chunk) + "\n").encode())
        pos = 0
        for sha in chunk:
            nl = out.index(b"\n", pos)
            hdr = out[pos:nl].split()
            size = int(hdr[2])
            data = out[nl + 1:nl + 1 + size]
            pos = nl + 1 + size + 1
            if b"\x00" in data[:4096]:
                continue
            for ln, v, which, s in _block_tokens(data.decode("utf-8", "replace"), block):
                where = blobs[sha]
                hits.append({"where": f"{where[0]}:{ln}", "also": len(where) - 1, "value": v, "which": which,
                             "text": s})
    return {"branches": branches, "unique_blobs": len(shas), "hits": hits, "name_hits": name_hits_,
            "missing_required": missing}


# ------------------------------------------------------------------------------------------------------------ free
def free_blocks(inv: dict, window: tuple[int, int], size: int, offset: int, step: int = 1000, rmax: int = 5,
                count: int = 10, align: int | None = None) -> list[dict]:
    """Aligned blocks in the window whose seeds and draw images touch no registry row (either space) and no inventory
    mention (any space; text mentions count against both). Mentions inside this folder (the D49 proposals) are
    ignored, as in ``check_block``."""
    align = align or size
    ivs = sorted([(e.lo, e.hi) for e in REGISTRY] + [(h.lo, h.hi) for h in inv["hits"]
                                                      if h.space != "offset" and not h.path.startswith(SELF_PREFIX)])
    union: list[list[int]] = []                       # disjoint, sorted union of every occupied interval
    for lo, hi in ivs:
        if union and lo <= union[-1][1] + 1:
            union[-1][1] = max(union[-1][1], hi)
        else:
            union.append([lo, hi])
    starts = [u[0] for u in union]

    def hit(lo, hi):
        i = bisect.bisect_right(starts, hi) - 1
        return i >= 0 and union[i][1] >= lo

    out = []
    a = ((window[0] + align - 1) // align) * align
    while a + size - 1 <= window[1] and len(out) < count:
        b = Block(a, a + size - 1, offset, step, rmax)
        if not hit(b.seed_lo, b.seed_hi) and not any(hit(lo, hi) for lo, hi in b.draw_ranges()):
            out.append({"seeds": [b.seed_lo, b.seed_hi], "draws": list(b.draw_span())})
        a += align
    return out


# ------------------------------------------------------------------------------------------------------------ report
def inventory_markdown(inv: dict, cls: dict) -> str:
    st = inv["stats"]
    L = ["# Seed / draw usage audit (generated by `seed_audit.py inventory`; UNSCORED; DRAFT)", "",
         f"Root `{inv['root']}`; {st['files']} files; content scanned {st['content_scanned']} (< {inv['max_bytes']} "
         f"bytes); content skipped by size {st['content_skipped_size']} (file names still read); binary files "
         f"(names only) {st['binary_names_only']}. Excluded: `logs/`, `experiments/E9_scored_g4/pilot_r2/run/`, "
         "`.git`, caches.", "",
         "## Registry rows with the evidence found inside them", "",
         "| Range | Space | Status | Use | Source | Strong hits | Text hits | DECISION_LOG rows | Examples |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(cls["rows"], key=lambda r: (r["entry"]["space"], r["entry"]["lo"])):
        e = r["entry"]
        L.append(f"| {e['lo']}-{e['hi']} | {e['space']} | {e['status']} | {e['use']} | {e['source']} | {r['strong']} "
                 f"| {r['text']} | {', '.join(r['decision_log'][:8])} | {'; '.join(r['examples'])} |")
    L += ["", "## UNREGISTERED strong evidence (records / plans / trial lists / manifests / record names outside every "
          "registry row; read by hand)", "", "| Range | Space | n | Kinds | Sources |", "|---|---|---|---|---|"]
    for c in cls["unregistered_strong"]:
        L.append(f"| {c['lo']}-{c['hi']} | {c['space']} | {c['n']} | {', '.join(c['kinds'])} | "
                 f"{'; '.join(c['sources'])} |")
    L += ["", "## Draw offsets found", "", "| Offset | Mentions | First sources |", "|---|---|---|"]
    for o in sorted(cls["offsets"]):
        L.append(f"| {o} | {len(cls['offsets'][o])} | {'; '.join(cls['offsets'][o][:3])} |")
    L += ["", f"## Unclassified text mentions: {len(cls['unclassified_text'])} merged intervals (keyword lines; "
          "mostly not seeds; see the JSON output)", ""]
    return "\n".join(L) + "\n"


def _jsonable(o):
    if isinstance(o, Hit):
        return asdict(o)
    if isinstance(o, set):
        return sorted(o)
    raise TypeError(type(o))


def _parse_range(s: str) -> tuple[int, int]:
    a, _, b = s.partition("-")
    return int(a), int(b or a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 seed / draw usage audit (read-only)")
    ap.add_argument("--root", default=str(REPO))
    ap.add_argument("--max-bytes", type=int, default=MAX_BYTES)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("inventory")
    i.add_argument("--md")
    i.add_argument("--json")
    c = sub.add_parser("check")
    f = sub.add_parser("free")
    for p in (c, f):
        p.add_argument("--git", default=WINDOWS_GIT if Path(WINDOWS_GIT).exists() else "git",
                       help="git used to read every branch (SEED-1; default: Windows git if present)")
        p.add_argument("--no-branches", action="store_true",
                       help="do not read branches (check: never clean; free: this checkout only)")
        p.add_argument("--offset", type=int, required=True)
        p.add_argument("--step", type=int, default=1000)
        p.add_argument("--rmax", type=int, default=5)
    c.add_argument("--seeds", required=True)
    c.add_argument("--names-root", action="append", default=[])
    c.add_argument("--json")
    c.add_argument("--own-block", help="G6 block tag of the checked block once registered (D53 F-1): its own "
                                       "registry rows are listed, not counted")
    f.add_argument("--window", required=True)
    f.add_argument("--size", type=int, default=1000)
    f.add_argument("--count", type=int, default=10)
    a = ap.parse_args(argv)
    root = Path(a.root)
    for o in (getattr(a, "md", None), getattr(a, "json", None)):
        if o and Path(o).exists():
            print(f"refused: {o} exists", file=sys.stderr)
            return 2
    inv = inventory(root, a.max_bytes)
    if a.cmd == "inventory":
        cls = classify(inv["hits"])
        md = inventory_markdown(inv, cls)
        if a.md:
            Path(a.md).write_text(md, encoding="utf-8")
        if a.json:
            Path(a.json).write_text(json.dumps({"stats": inv["stats"], "skipped_big": inv["skipped_big"],
                                                "classified": cls}, indent=1, default=_jsonable), encoding="utf-8")
        print(md if not a.md else f"wrote {a.md}")
        return 0
    if a.cmd == "free":
        if not a.no_branches:
            inv["hits"] = inv["hits"] + branch_inventory(root, a.git, a.max_bytes)
        for b in free_blocks(inv, _parse_range(a.window), a.size, a.offset, a.step, a.rmax, a.count):
            print(f"seeds {b['seeds'][0]}-{b['seeds'][1]}  draws {b['draws'][0]}-{b['draws'][1]}")
        return 0
    lo, hi = _parse_range(a.seeds)
    res = check_block(root, Block(lo, hi, a.offset, a.step, a.rmax), a.max_bytes, a.names_root,
                      None if a.no_branches else a.git, inv, require_branches=True, own_block=a.own_block)
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, default=_jsonable), encoding="utf-8")
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in res.items() if k != "branches"}, indent=1))
    if res["branches"]:
        print(f"branches {len(res['branches']['branches'])}, unique blobs {res['branches']['unique_blobs']}, "
              f"content hits {len(res['branches']['hits'])}, name hits {len(res['branches']['name_hits'])}, "
              f"missing required {res['branches']['missing_required']}")
    return 0 if res["clean"] else 1


if __name__ == "__main__":
    sys.exit(main())
