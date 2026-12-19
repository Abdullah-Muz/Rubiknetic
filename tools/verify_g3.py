#!/usr/bin/env python3
"""Read-only, independent re-check of the G3 closure numbers from the committed records. Writes nothing.

G3 was closed as a neutral comparison (DECISION_LOG P-166) after two UNSCORED single-seed SAC pilots judged against
the classical controller B0 on the 40 pilot starts 50000-50039. Unlike tools/verify_g1.py and tools/verify_g2.py, which
call the frozen gate analysis, this tool shares NO code with the original G3 analysis
(`experiments/G3_env/pilot_analysis/analyze_pilot.py`, `b0_rate/run_b0_rate.py`, `train/eval_policy.py`): it reads the
per-episode records `ep_<seed>.json` and recounts everything with its own code (classification, pairing, McNemar,
Wilson, the P-155 rule). The original analysis outputs (`summary.json` files) are read only to compare with.

What is checked (exit 1 if any check fails):
  1. Records: 40 files per arm; seed fields agree; each record is either a void start (screened out before arm B acts,
     unscored) or a scored episode; the void-start seeds and every episode specification are identical in all arms
     (pairing by seed is valid); scored episodes: `g2_pass` is consistent with `fail_reasons`; every number printed in
     a fail reason is beyond its G2 limit; for records that carry G2's per-move flags (pilot 2), the move- and
     trial-level fail reasons are re-derived from the flags and totals with G2's documented limits and must equal the
     recorded ones, and the environment hook's per-move flags must equal G2's.
  2. P-156 (4) judging: a truncated, void-in-episode, harness-flag-mismatch or non-finite episode counts as a failure
     (none is expected; any is listed). The judged model of each arm is named in its records.
  3. Counts per arm (B0, pilot 1 at 30k and 50k, pilot 2 checkpoints 10k-40k and final): scored, void, passes, Wilson
     95 % interval; paired with B0 by seed: both pass (a), B0 failures fixed (b), B0 passes broken (c), both fail (d),
     exact two-sided McNemar p. Each is compared with the documented value (DECISION_LOG P-155/P-158, G3 write-up,
     B0 README) and with the committed `eval_*/summary.json` and `analysis_*/summary.json`.
  4. The P-155 rule as written in the decision log (the tool checks the rule text is still there, verbatim): Go /
     One more try / Stop for the pilot-2 final model (expected Stop, P-158), and for pilot 1 (the write-up's
     `INFERENCE` that pilot 1 would have been a stop).
  5. Every documented claim the tool compares with is anchored by an exact text quote in its source file; a missing
     quote means the document changed and the expectation must be reviewed (exit 1).
  6. G2 limits used in step 1 are re-read as text from `experiments/E8_scored_g2/trials.py` (not imported) and must
     equal the values coded here.

Limits (stated in the output): B0 and pilot-1 records carry only G2's verdict and fail reasons, not the per-move
flags, so for them pass/fail is G2's recorded classification (checked for consistency, not re-derived). G2's
integrity, magnet and start checks are not in any G3 record; the re-derivation covers the per-move and trial parts.

Read-only guarantees: as tools/verify_g1.py (no bytecode, a write-refusing audit hook on the repository, a
before/after listing of experiments/G3_env). git (default on; `--skip-git-check` turns it off and says so) is used
read-only: `git status --porcelain` and `git ls-files` over the inputs (uncommitted, untracked or untracked-on-disk
input files mean the result is not from committed records: exit 1), and `git log -1` per record folder for provenance.

Exit codes: 0 every check passes; 1 any difference, inconsistency, missing anchor, uncommitted input or write
attempt; 2 an input is missing (or git is missing when the check is not skipped).

Usage (WSL, repository root; 7-12 s and 19 MB on the record host, records read over /mnt/c; no MuJoCo import):
    ~/.venvs/rubiknetic/bin/python -B tools/verify_g3.py [--repo PATH] [--skip-git-check] [--full]
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True        # before any repository import

import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_g1 import (DEFAULT_REPO, EXIT_DIFF, EXIT_MISSING, EXIT_SAME, WriteBlocked, git,  # noqa: E402
                       install_write_guard, peak_rss_mb, snapshot, snapshot_changes)

G3_DIR = Path("experiments") / "G3_env"
SEEDS = tuple(range(50000, 50040))                      # the 40 pilot starts (P-155: "50000-50039")
B0 = "B0"
# arm -> (records folder, analysis summary or None, expected model path suffix in the records)
ARMS = {
    B0: ("b0_rate/results", None, None),
    "pilot1_30k": ("train/pilot1/eval_sac30k", "train/pilot1/analysis_sac30k/summary.json",
                   "g3pilot_sac/checkpoints/sac_30000_steps.zip"),
    "pilot1_50k": ("train/pilot1/eval_sac50k", "train/pilot1/analysis_sac50k/summary.json",
                   "g3pilot_sac/final_model.zip"),
    "pilot2_10k": ("train/pilot2/eval_ck10000", "train/pilot2/analysis_ck10000/summary.json",
                   "g3pilot2_sac/checkpoints/sac_10000_steps.zip"),
    "pilot2_20k": ("train/pilot2/eval_ck20000", "train/pilot2/analysis_ck20000/summary.json",
                   "g3pilot2_sac/checkpoints/sac_20000_steps.zip"),
    "pilot2_30k": ("train/pilot2/eval_ck30000", "train/pilot2/analysis_ck30000/summary.json",
                   "g3pilot2_sac/checkpoints/sac_30000_steps.zip"),
    "pilot2_40k": ("train/pilot2/eval_ck40000", "train/pilot2/analysis_ck40000/summary.json",
                   "g3pilot2_sac/checkpoints/sac_40000_steps.zip"),
    "pilot2_final": ("train/pilot2/eval_final", "train/pilot2/analysis_final/summary.json",
                     "g3pilot2_sac/final_model.zip"),
}
JUDGED = "pilot2_final"                                 # P-156 (4): "the final model only is judged"

DOC_LOG = Path("docs") / "DECISION_LOG.md"
DOC_G3 = Path("docs") / "writeup" / "G3_DRAFT.md"
DOC_B0 = G3_DIR / "b0_rate" / "README.md"
G2_TRIALS = Path("experiments") / "E8_scored_g2" / "trials.py"

# G2's per-move and trial limits (experiments/E8_scored_g2/trials.py, P-119 / revision 2 / P-125); re-read as text.
G2_LIMITS = {"MOVE_SLIP_MM": 1.0, "TOTAL_SLIP_MM": 2.0, "TOTAL_ROT_DEG": 2.0, "RESIDUAL_END_MAX_DEG": 4.0}

# P-155 as written in docs/DECISION_LOG.md (thresholds coded here; the text must still be in the log).
P155_GO_PASSES, P155_GO_FIXED = 24, 2
P155_TRY_PASSES, P155_TRY_FIXED = 21, 1

# Documented claims. Each entry: arm, quantity, expected value, source label. Quantities: scored, void, pass,
# wilson (percent, 1 decimal), a, b, c, d, b_seeds, c_seeds, p (2 significant digits), verdict, fail_seeds,
# void_seeds, move_flags (set of per-move failing flags over all scored episodes), trial_only_fail_seeds, guard_stops.
VOID_SEEDS = [50004, 50005, 50006, 50020, 50024, 50036, 50038]
CLAIMS = [
    (B0, "scored", 33, "b0_rate/README.md; P-155 'B0's 24/33'"),
    (B0, "void", 7, "b0_rate/README.md"),
    (B0, "void_seeds", VOID_SEEDS, "analysis_final/summary.md excluded seeds (G3 write-up: 7 void in both arms)"),
    (B0, "pass", 24, "b0_rate/README.md; DECISION_LOG P-155, P-158"),
    (B0, "wilson", (55.8, 84.9), "G3_DRAFT.md B0 row"),
    (B0, "move_flags", ["ok_core_rot"], "b0_rate/README.md 'Every failure is excess core rotation'; G3_DRAFT.md G3.7"),
    (B0, "trial_only_fail_seeds", [50010], "b0_rate/README.md 'seed 50010 fails only the trial-level total'"),
    ("pilot1_30k", "pass", 12, "DECISION_LOG P-155 '12/33 (30k)'; G3_DRAFT.md pilot-1 table"),
    ("pilot1_30k", "wilson", (22.2, 53.4), "G3_DRAFT.md pilot-1 table"),
    ("pilot1_30k", "a", 12, "G3_DRAFT.md pilot-1 table"),
    ("pilot1_30k", "b", 0, "DECISION_LOG P-155 '0 B0 failures fixed'; G3_DRAFT.md"),
    ("pilot1_30k", "c", 12, "G3_DRAFT.md pilot-1 table"),
    ("pilot1_30k", "d", 9, "G3_DRAFT.md pilot-1 table"),
    ("pilot1_30k", "p", 4.9e-4, "G3_DRAFT.md pilot-1 table"),
    ("pilot1_30k", "verdict", "Stop", "G3_DRAFT.md G3.6 (INFERENCE: pilot 1 would have been a stop)"),
    ("pilot1_50k", "pass", 7, "DECISION_LOG P-155 'deterministic 7/33 (50k)'; G3_DRAFT.md pilot-1 table"),
    ("pilot1_50k", "wilson", (10.7, 37.8), "G3_DRAFT.md pilot-1 table"),
    ("pilot1_50k", "a", 7, "G3_DRAFT.md pilot-1 table"),
    ("pilot1_50k", "b", 0, "DECISION_LOG P-155 '0 B0 failures fixed'; G3_DRAFT.md"),
    ("pilot1_50k", "c", 17, "G3_DRAFT.md pilot-1 table"),
    ("pilot1_50k", "d", 9, "G3_DRAFT.md pilot-1 table"),
    ("pilot1_50k", "p", 1.5e-5, "G3_DRAFT.md pilot-1 table"),
    ("pilot1_50k", "guard_stops", 4, "G3_DRAFT.md G3.3 'guard stops (4 in the 50k evaluation)'"),
    ("pilot1_50k", "verdict", "Stop", "G3_DRAFT.md G3.6 (INFERENCE: pilot 1 would have been a stop)"),
    ("pilot2_10k", "pass", 18, "G3_DRAFT.md checkpoint table"),
    ("pilot2_10k", "b", 0, "G3_DRAFT.md checkpoint table"),
    ("pilot2_10k", "c", 6, "G3_DRAFT.md checkpoint table"),
    ("pilot2_10k", "p", 0.031, "G3_DRAFT.md checkpoint table"),
    ("pilot2_20k", "pass", 13, "G3_DRAFT.md checkpoint table"),
    ("pilot2_20k", "b", 1, "G3_DRAFT.md checkpoint table"),
    ("pilot2_20k", "b_seeds", [50003], "G3_DRAFT.md checkpoint table '1 (50003)'"),
    ("pilot2_20k", "c", 12, "G3_DRAFT.md checkpoint table"),
    ("pilot2_20k", "p", 0.0034, "G3_DRAFT.md checkpoint table"),
    ("pilot2_30k", "pass", 11, "G3_DRAFT.md checkpoint table"),
    ("pilot2_30k", "b", 0, "G3_DRAFT.md checkpoint table"),
    ("pilot2_30k", "c", 13, "G3_DRAFT.md checkpoint table"),
    ("pilot2_30k", "p", 2.4e-4, "G3_DRAFT.md checkpoint table"),
    ("pilot2_40k", "pass", 13, "G3_DRAFT.md checkpoint table"),
    ("pilot2_40k", "b", 0, "G3_DRAFT.md checkpoint table"),
    ("pilot2_40k", "c", 11, "G3_DRAFT.md checkpoint table"),
    ("pilot2_40k", "p", 9.8e-4, "G3_DRAFT.md checkpoint table"),
    ("pilot2_final", "scored", 33, "DECISION_LOG P-155 'same 33 valid pilot seeds'"),
    ("pilot2_final", "void_seeds", VOID_SEEDS, "G3_DRAFT.md '7 void in both'"),
    ("pilot2_final", "pass", 22, "DECISION_LOG P-158 'final model 22/33'"),
    ("pilot2_final", "wilson", (49.6, 80.2), "G3_DRAFT.md G3.7"),
    ("pilot2_final", "a", 22, "G3_DRAFT.md G3.7 'Both pass 22'"),
    ("pilot2_final", "b", 0, "DECISION_LOG P-158 '0 B0 failures fixed'"),
    ("pilot2_final", "c", 2, "DECISION_LOG P-158 '2 broken'"),
    ("pilot2_final", "c_seeds", [50007, 50018], "G3_DRAFT.md G3.7 '(50007, 50018)'"),
    ("pilot2_final", "d", 9, "G3_DRAFT.md G3.7 'both fail 9'"),
    ("pilot2_final", "p", 0.5, "DECISION_LOG P-158 'exact McNemar p = 0.5'"),
    ("pilot2_final", "move_flags", ["ok_core_rot"], "G3_DRAFT.md G3.7 'every per-move failure is ok_core_rot'"),
    ("pilot2_final", "verdict", "Stop", "DECISION_LOG P-158 'under P-155 this is **Stop**'"),
]

# Exact quotes that anchor the claims above (file, text). A missing quote fails the check.
ANCHORS = [
    (DOC_LOG, "is judged by its deterministic policy on the same 33 valid pilot seeds (50000-50039) against B0's "
              "24/33, paired per seed"),
    (DOC_LOG, ">= 24/33 passes AND >= 2 B0 failures fixed AND B0 passes broken <= B0 failures fixed"),
    (DOC_LOG, "**One more try** (exactly one targeted change, e.g. a longer run with the same settings, then this rule "
              "again): >= 21/33 AND >= 1 B0 failure fixed"),
    (DOC_LOG, "**Stop** (anything else)"),
    (DOC_LOG, "deterministic 7/33 (50k) and 12/33 (30k), 0 B0 failures fixed"),
    (DOC_LOG, "the final model only is judged; a truncated, void-in-episode or non-finite pilot-2 evaluation episode "
              "counts as a failure"),
    (DOC_LOG, "final model 22/33 vs B0 24/33 on the paired pilot seeds, 0 B0 failures fixed, 2 broken (both B0's "
              "closest passes), exact McNemar p = 0.5; under P-155 this is **Stop**"),
    (DOC_B0, "**33 scored episodes: 24 pass, 9 fail (27 %).**"),
    (DOC_B0, "**7 of 40 starts void (17.5 %)**"),
    (DOC_B0, "seed\n  50010 fails only the trial-level total"),
    (DOC_G3, "| B0 | 24/33 = 72.7 % [55.8, 84.9] |"),
    (DOC_G3, "| SAC 30k checkpoint | 12/33 = 36.4 % [22.2, 53.4] | 12 | **0** | 12 | 9 | 4.9e-4 |"),
    (DOC_G3, "| SAC 50k final | 7/33 = 21.2 % [10.7, 37.8] | 7 | **0** | 17 | 9 | 1.5e-5 |"),
    (DOC_G3, "**guard stops** (4 in the 50k evaluation)"),
    (DOC_G3, "pilot 1 (7/33 and 12/33, 0 B0 failures fixed) would have been a **stop**"),
    (DOC_G3, "22/33 = 66.7 % [49.6, 80.2] vs B0 24/33 = 72.7 % [55.8, 84.9]. Both pass 22, B0 failures fixed (b) **0**, "
             "B0 passes\nbroken (c) **2** (50007, 50018), both fail 9; exact McNemar p = 0.5"),
    (DOC_G3, "In both arms every per-move failure is `ok_core_rot`"),
    (DOC_G3, "| 10k | 18/33 | 0 | 6 | 0.031 |"),
    (DOC_G3, "| 20k | 13/33 | 1 (50003) | 12 | 0.0034 |"),
    (DOC_G3, "| 30k | 11/33 | 0 | 13 | 2.4e-4 |"),
    (DOC_G3, "| 40k | 13/33 | 0 | 11 | 9.8e-4 |"),
    (DOC_G3, "| 50k (final) | 22/33 | 0 | 2 | 0.5 |"),
]


# ---- pure functions (tested on fixtures) -----------------------------------------------------------------------------
def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar test: binomial(b + c, 1/2), twice the smaller tail, capped at 1."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2.0 * tail)


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval for k successes in n, in percent."""
    if n == 0:
        return (0.0, 100.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (100 * (mid - half), 100 * (mid + half))


def sig2(x: float) -> float:
    """x rounded to 2 significant digits (how the write-up prints p)."""
    return float(f"{x:.2g}")


def p155_verdict(passes: int, fixed: int, broken: int) -> str:
    """DECISION_LOG P-155: Go / One more try / Stop."""
    if passes >= P155_GO_PASSES and fixed >= P155_GO_FIXED and broken <= fixed:
        return "Go"
    if passes >= P155_TRY_PASSES and fixed >= P155_TRY_FIXED:
        return "One more try"
    return "Stop"


_NUM = r"(-?\d+(?:\.\d+)?)"
_MOVE_RE = re.compile(r"^move (\d+) ([^:]+): (.+)$")
_TRIAL_NUM = (("total core rotation", re.compile(rf"^total core rotation {_NUM} deg$"), "TOTAL_ROT_DEG"),
              ("total core slip", re.compile(rf"^total core slip {_NUM} mm$"), "TOTAL_SLIP_MM"),
              ("a cubie is misaligned", re.compile(rf"^a cubie is misaligned by {_NUM} deg at the end$"),
               "RESIDUAL_END_MAX_DEG"))
_SLIP_RE = re.compile(rf"^core slip {_NUM} mm$")


def parse_reasons(reasons: list[str]) -> dict:
    """Split G2 fail-reason strings: {'moves': {index: [flags]}, 'trial': {kind: value}, 'other': [str]}."""
    out = {"moves": {}, "trial": {}, "other": [], "bad_numbers": []}
    for s in reasons:
        m = _MOVE_RE.match(s)
        if m:
            flags = [f.strip() for f in m.group(3).split(",")]
            out["moves"][int(m.group(1))] = flags
            for f in flags:
                ms = _SLIP_RE.match(f)
                if ms and not float(ms.group(1)) > G2_LIMITS["MOVE_SLIP_MM"]:
                    out["bad_numbers"].append(s)
            continue
        for kind, rx, lim in _TRIAL_NUM:
            if s.startswith(kind):
                mt = rx.match(s)
                if not mt:
                    out["other"].append(s)
                else:
                    v = float(mt.group(1))
                    out["trial"][kind] = v
                    if not v > G2_LIMITS[lim]:
                        out["bad_numbers"].append(s)
                break
        else:
            if s == "final state does not match the oracle":
                out["trial"]["oracle"] = True
            else:
                out["other"].append(s)
    return out


def rederive_reasons(rec: dict) -> dict:
    """Move- and trial-level G2 fail reasons re-derived from the per-move flags and trial totals in the record,
    with G2's documented limits. Returns the same shape as parse_reasons (flags without numbers)."""
    out = {"moves": {}, "trial": {}}
    for i, pm in enumerate(rec.get("g2_per_move") or [], start=1):
        bad = [k for k, v in pm.items() if k.startswith("ok_") and k != "ok_all" and not v]
        if pm.get("jam_stop") is not None:
            bad.append("guard stop")
        if pm.get("core_slip_mm", 0.0) > G2_LIMITS["MOVE_SLIP_MM"]:
            bad.append("core slip")
        if bad:
            out["moves"][i] = bad
    t = rec.get("g2_trial") or {}
    if t.get("core_rot_total_deg") is not None and t["core_rot_total_deg"] > G2_LIMITS["TOTAL_ROT_DEG"]:
        out["trial"]["total core rotation"] = t["core_rot_total_deg"]
    if t.get("core_slip_total_mm") is not None and t["core_slip_total_mm"] > G2_LIMITS["TOTAL_SLIP_MM"]:
        out["trial"]["total core slip"] = t["core_slip_total_mm"]
    if t.get("residual_end_deg") and max(t["residual_end_deg"]) > G2_LIMITS["RESIDUAL_END_MAX_DEG"]:
        out["trial"]["a cubie is misaligned"] = max(t["residual_end_deg"])
    if (rec.get("info") or {}).get("final_matches_oracle") is False:
        out["trial"]["oracle"] = True
    return out


def _flags_only(moves: dict) -> dict:
    return {i: sorted("core slip" if f.startswith("core slip") else f for f in fl) for i, fl in moves.items()}


def _finite(xs) -> bool:
    for x in xs or []:
        if isinstance(x, list):
            if not _finite(x):
                return False
        elif isinstance(x, (int, float)) and not math.isfinite(x):
            return False
        elif x is None or isinstance(x, str):
            return False
    return True


def check_record(rec: dict, seed: int, arm: str, model_suffix: str | None) -> dict:
    """Classify one record and list its problems. status: 'void' | 'scored' | 'bad'.
    pass_rule: the P-156 (4) judged pass (False for truncated / void-in-episode / flag mismatch / non-finite)."""
    res = {"seed": seed, "status": "bad", "recorded_pass": None, "pass_rule": None, "problems": [], "notes": [],
           "move_flags": set(), "trial_only": False, "guard_stop": False, "rederived": False}
    P = res["problems"]
    if rec.get("seed") != seed:
        P.append(f"record seed {rec.get('seed')} != file seed {seed}")
    spec = rec.get("episode_spec")
    if not isinstance(spec, dict) or spec.get("seed") != seed:
        P.append("episode_spec missing or for another seed")
    if model_suffix is None:
        if rec.get("policy") != "zero":
            P.append(f"B0 record policy {rec.get('policy')!r}, expected 'zero' (B0 = zero residual)")
    elif not str(rec.get("model", "")).endswith(model_suffix):
        P.append(f"model {rec.get('model')!r} is not ...{model_suffix}")
    has_void, has_info = "void_start" in rec, "info" in rec
    if has_void and not has_info:
        if not isinstance(rec["void_start"], str) or not rec["void_start"]:
            P.append("void_start without a reason")
        res["status"] = "void"
        return res
    if has_void == has_info:
        P.append("record is neither a void start nor a scored episode" if not has_void else
                 "record has both void_start and info")
        return res
    info = rec["info"]
    res["status"] = "scored"
    if info.get("seed") != seed:
        P.append(f"info.seed {info.get('seed')} != {seed}")
    gp, fr = info.get("g2_pass"), info.get("fail_reasons")
    if not isinstance(gp, bool) or not isinstance(fr, list):
        P.append("g2_pass or fail_reasons missing")
        return res
    res["recorded_pass"] = gp
    if gp != (len(fr) == 0):
        P.append(f"g2_pass={gp} but {len(fr)} fail reason(s)")
    parsed = parse_reasons(fr)
    for s in parsed["bad_numbers"]:
        P.append(f"fail reason within its G2 limit: {s!r}")
    for fl in parsed["moves"].values():
        res["move_flags"].update(f for f in fl if f.startswith("ok_"))
        if "guard stop" in fl:
            res["guard_stop"] = True
    res["trial_only"] = bool(fr) and not parsed["moves"] and set(parsed["trial"]) <= {"total core rotation",
                                                                                      "total core slip"}
    # P-156 (4)
    judged_fail = []
    if rec.get("truncated") is not False or rec.get("terminated") is not True:
        judged_fail.append(f"terminated={rec.get('terminated')}, truncated={rec.get('truncated')}")
    if info.get("void"):
        judged_fail.append(f"void in episode: {info.get('void')}")
    if rec.get("harness_flag_mismatch") or info.get("harness_flag_mismatch"):
        judged_fail.append("harness flag mismatch")
    if not _finite(rec.get("rewards")) or ("actions" in rec and not _finite(rec["actions"])):
        judged_fail.append("non-finite reward or action")
    res["notes"] += judged_fail
    res["pass_rule"] = gp and not judged_fail
    # re-derivation from G2's per-move flags (pilot-2 records)
    if "g2_per_move" in rec:
        res["rederived"] = True
        n_moves = len(str(info.get("moves", "")).split())
        pms = rec["g2_per_move"]
        if len(pms) != n_moves and not any(o.endswith("moves recorded") for o in parsed["other"]):
            P.append(f"{len(pms)}/{n_moves} moves recorded but no such fail reason")
        for i, pm in enumerate(pms, start=1):
            oks = {k: v for k, v in pm.items() if k.startswith("ok_") and k != "ok_all"}
            if "ok_all" in pm and pm["ok_all"] != all(oks.values()):
                P.append(f"move {i}: ok_all={pm['ok_all']} disagrees with its ok_* flags")
        mine = rederive_reasons(rec)
        if _flags_only(mine["moves"]) != _flags_only(parsed["moves"]):
            P.append(f"per-move fail reasons: recorded {_flags_only(parsed['moves'])} != re-derived "
                     f"{_flags_only(mine['moves'])}")
        rec_trial = {k: v for k, v in parsed["trial"].items()}
        if set(mine["trial"]) != set(rec_trial):
            P.append(f"trial fail reasons: recorded {sorted(rec_trial)} != re-derived {sorted(mine['trial'])}")
        else:
            for k, v in mine["trial"].items():
                if k != "oracle" and abs(round(v, 2) - rec_trial[k]) > 0.0051:
                    P.append(f"trial value {k}: recorded {rec_trial[k]} != re-derived {v:.2f}")
        rederived_pass = not mine["moves"] and not mine["trial"]
        if gp and not rederived_pass:
            P.append("recorded pass but the per-move / trial flags fail")
        if not gp and rederived_pass and not parsed["other"]:
            P.append("recorded fail but neither the flags nor any other reason explain it")
        mf = rec.get("move_flags")
        if mf is not None:                                   # environment hook vs G2 (eval_policy's flag check)
            if len(mf) != len(pms):
                P.append(f"hook recorded {len(mf)} moves, G2 {len(pms)}")
            for i, (h, g) in enumerate(zip(mf, pms), start=1):
                hk = {k: v for k, v in h.items() if k.startswith("ok_")}
                gk = {k: g.get(k) for k in hk}
                if hk != gk:
                    P.append(f"move {i}: hook flags differ from G2's")
                want = (all(v for k, v in hk.items() if k != "ok_all") and not h.get("guard_stop")
                        and h.get("core_slip_mm", 0.0) <= G2_LIMITS["MOVE_SLIP_MM"])
                if "g2_move_ok" in h and h["g2_move_ok"] != want:
                    P.append(f"move {i}: g2_move_ok={h['g2_move_ok']} but the flags give {want}")
    return res


def pair(b0: dict[int, dict], arm: dict[int, dict]) -> dict:
    """Pair two arms by seed over seeds scored in both (with P-156 (4) judged pass)."""
    a = b = c = d = 0
    b_seeds, c_seeds = [], []
    for s in sorted(set(b0) & set(arm)):
        r0, r1 = b0[s], arm[s]
        if r0["status"] != "scored" or r1["status"] != "scored":
            continue
        p0, p1 = r0["pass_rule"], r1["pass_rule"]
        if p0 and p1:
            a += 1
        elif not p0 and p1:
            b += 1
            b_seeds.append(s)
        elif p0 and not p1:
            c += 1
            c_seeds.append(s)
        else:
            d += 1
    return {"pairs": a + b + c + d, "a": a, "b": b, "c": c, "d": d, "b_seeds": b_seeds, "c_seeds": c_seeds,
            "p": mcnemar_exact(b, c)}


def arm_stats(recs: dict[int, dict]) -> dict:
    sc = [r for r in recs.values() if r["status"] == "scored"]
    k = sum(bool(r["pass_rule"]) for r in sc)
    flags = set()
    for r in sc:
        flags |= r["move_flags"]
    return {"scored": len(sc), "void": sum(r["status"] == "void" for r in recs.values()),
            "bad": sum(r["status"] == "bad" for r in recs.values()), "pass": k,
            "recorded_pass": sum(bool(r["recorded_pass"]) for r in sc), "wilson": wilson(k, len(sc)),
            "fail_seeds": sorted(r["seed"] for r in sc if not r["pass_rule"]),
            "void_seeds": sorted(r["seed"] for r in recs.values() if r["status"] == "void"),
            "move_flags": sorted(flags), "trial_only_fail_seeds": sorted(r["seed"] for r in sc if r["trial_only"]),
            "guard_stops": sum(r["guard_stop"] for r in sc), "rederived": sum(r["rederived"] for r in sc),
            "judged_fail_notes": {r["seed"]: r["notes"] for r in sc if r["notes"]}}


def claim_value(quantity: str, st: dict, pr: dict | None, verdict: str | None):
    if quantity in ("a", "b", "c", "d", "b_seeds", "c_seeds", "p"):
        return None if pr is None else pr[quantity]
    if quantity == "verdict":
        return verdict
    return st[quantity]


def claim_equal(quantity: str, got, want) -> bool:
    if got is None:
        return False
    if quantity == "p":
        return sig2(got) == want
    if quantity == "wilson":
        return (round(got[0], 1), round(got[1], 1)) == tuple(want)
    return got == want


def fmt(quantity: str, v) -> str:
    if v is None:
        return "n/a"
    if quantity == "p":
        return f"{v:.3g}"
    if quantity == "wilson":
        return f"[{v[0]:.1f}, {v[1]:.1f}]"
    return str(v)


def read_g2_limits(text: str) -> dict:
    """The four limits as written in trials.py (text only)."""
    out = {}
    m = re.search(r"^TOTAL_SLIP_MM, TOTAL_ROT_DEG = ([\d.]+), ([\d.]+)", text, re.M)
    if m:
        out["TOTAL_SLIP_MM"], out["TOTAL_ROT_DEG"] = float(m.group(1)), float(m.group(2))
    for k in ("MOVE_SLIP_MM", "RESIDUAL_END_MAX_DEG"):
        m = re.search(rf"^{k} = ([\d.]+)", text, re.M)
        if m:
            out[k] = float(m.group(1))
    return out


# ---- inputs, git -----------------------------------------------------------------------------------------------------
def input_paths() -> list[Path]:
    """Every repository path the re-check reads (relative)."""
    out = [DOC_LOG, DOC_G3, DOC_B0, G2_TRIALS, G3_DIR / ARMS[B0][0] / "summary.json"]
    for folder, analysis, _ in ARMS.values():
        out += [G3_DIR / folder / f"ep_{s}.json" for s in SEEDS]
        out.append(G3_DIR / folder / "summary.json")
        if analysis:
            out.append(G3_DIR / analysis)
    return sorted(set(out))


def git_check(repo: Path) -> dict:
    """Read-only: input files not tracked, modified or untracked; last commit per record folder."""
    res = {"error": None, "head": None, "untracked_or_dirty": [], "not_tracked": [], "provenance": {}}
    paths = [p.as_posix() for p in input_paths()]
    try:
        res["head"] = git(repo, "rev-parse", "HEAD")
        dirty = git(repo, "status", "--porcelain", "--", *paths)
        tracked = set(git(repo, "ls-files", "--", *paths).splitlines())
        for folder, analysis, _ in ARMS.values():
            p = (G3_DIR / folder).as_posix()
            res["provenance"][p] = git(repo, "log", "-1", "--format=%h %cs", "--", p)
    except FileNotFoundError:
        res["error"] = "git not found"
    except subprocess.CalledProcessError as e:
        res["error"] = f"git failed ({e.returncode}): {(e.stderr or '').strip()[:300]}"
    else:
        res["untracked_or_dirty"] = [x for x in dirty.splitlines() if x]
        res["not_tracked"] = [p for p in paths if p not in tracked]
    return res


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Read-only, independent re-check of the G3 closure numbers; writes "
                                             "nothing.")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO, help="repository root (default: this tool's parent)")
    ap.add_argument("--skip-git-check", action="store_true",
                    help="do not run the read-only git check of the inputs (the output says it was skipped)")
    ap.add_argument("--full", action="store_true", help="print the per-seed table")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    a = parse_args(argv)
    t0 = time.time()
    repo = a.repo.resolve()
    miss = [str(repo / p) for p in input_paths() if not (repo / p).is_file()]
    if miss:
        print(f"G3 re-check: INPUTS MISSING (exit 2): {len(miss)} file(s)", *miss[:20], sep="\n  ")
        return EXIT_MISSING
    g3 = repo / G3_DIR
    before = snapshot(g3)
    install_write_guard(repo)
    failures: list[str] = []
    try:
        texts = {p: (repo / p).read_text(encoding="utf-8") for p in (DOC_LOG, DOC_G3, DOC_B0, G2_TRIALS)}
        recs: dict[str, dict[int, dict]] = {}
        raw_specs: dict[str, dict[int, object]] = {}
        for arm, (folder, _, suffix) in ARMS.items():
            recs[arm], raw_specs[arm] = {}, {}
            for s in SEEDS:
                rec = json.loads((g3 / folder / f"ep_{s}.json").read_text())
                recs[arm][s] = check_record(rec, s, arm, suffix)
                raw_specs[arm][s] = rec.get("episode_spec")
        summaries = {arm: json.loads((g3 / folder / "summary.json").read_text()) for arm, (folder, _, _) in ARMS.items()}
        analyses = {arm: json.loads((g3 / an).read_text()) for arm, (_, an, _) in ARMS.items() if an}
    except WriteBlocked as e:
        print(f"G3 re-check: FAILED, something tried to write: {e}")
        return EXIT_DIFF

    print(f"repository: {repo}")
    print("G3 closure re-check: records only, independent code (no import from experiments/G3_env); no simulation")

    # 6. G2 limits as written
    lim = read_g2_limits(texts[G2_TRIALS])
    ok_lim = lim == G2_LIMITS
    print(f"G2 limits re-read from {G2_TRIALS.as_posix()}: {lim} -> {'equal' if ok_lim else 'DIFFERENT'} to the coded "
          f"{G2_LIMITS}")
    if not ok_lim:
        failures.append("G2 limits differ")

    # 1-2. records
    n_prob = 0
    print("records (40 starts per arm, seeds 50000-50039):")
    stats = {}
    for arm in ARMS:
        st = stats[arm] = arm_stats(recs[arm])
        probs = [(s, p) for s, r in recs[arm].items() for p in r["problems"]]
        n_prob += len(probs)
        print(f"  {arm:13s} scored {st['scored']}, void {st['void']}, unreadable {st['bad']}; recorded G2 pass "
              f"{st['recorded_pass']}, judged pass (P-156 (4)) {st['pass']}; flags re-derived for {st['rederived']}; "
              f"problems {len(probs)}")
        for s, p in probs[:10]:
            print(f"      {s}: {p}")
        for s, notes in st["judged_fail_notes"].items():
            print(f"      {s}: counted as a failure under P-156 (4): {'; '.join(notes)}")
    if n_prob:
        failures.append(f"{n_prob} record problem(s)")
    void_sets = {arm: tuple(st["void_seeds"]) for arm, st in stats.items()}
    same_void = len(set(void_sets.values())) == 1
    spec_diff = sorted({s for arm in ARMS for s in SEEDS if raw_specs[arm][s] != raw_specs[B0][s]})
    print(f"  void-start seeds identical in all arms: {same_void} {list(void_sets[B0])}")
    print(f"  episode specification identical to B0's for every seed and arm: {not spec_diff}"
          + (f" (differs: {spec_diff[:10]})" if spec_diff else ""))
    if not same_void:
        failures.append("void-start seeds differ between arms")
    if spec_diff:
        failures.append("episode specifications differ between arms")

    # 3-4. counts, pairing, verdicts
    pairs = {arm: pair(recs[B0], recs[arm]) for arm in ARMS if arm != B0}
    verdicts = {arm: p155_verdict(stats[arm]["pass"], pr["b"], pr["c"]) for arm, pr in pairs.items()}
    print("recount, paired with B0 by seed (a both pass, b B0 failures fixed, c B0 passes broken, d both fail):")
    print(f"  {'B0':13s} {stats[B0]['pass']}/{stats[B0]['scored']} {fmt('wilson', stats[B0]['wilson'])}; "
          f"failures {stats[B0]['fail_seeds']}")
    for arm, pr in pairs.items():
        st = stats[arm]
        bs = f" {pr['b_seeds']}" if pr["b_seeds"] else ""
        cs = f" {pr['c_seeds']}" if 0 < len(pr["c_seeds"]) <= 4 else ""
        print(f"  {arm:13s} {st['pass']}/{st['scored']} {fmt('wilson', st['wilson'])}; pairs {pr['pairs']}: a {pr['a']}, "
              f"b {pr['b']}{bs}, c {pr['c']}{cs}, d {pr['d']}; McNemar p {pr['p']:.3g}; P-155 rule: {verdicts[arm]}")

    print("documented claims:")
    n_bad_claims = 0
    for arm, q, want, src in CLAIMS:
        got = claim_value(q, stats[arm], pairs.get(arm), verdicts.get(arm))
        ok = claim_equal(q, got, want)
        n_bad_claims += not ok
        print(f"  [{'OK' if ok else 'NO'}] {arm} {q}: recount {fmt(q, got)}, documented {fmt(q, want)} ({src})")
    print(f"  {len(CLAIMS) - n_bad_claims} of {len(CLAIMS)} documented numbers reproduced")
    if n_bad_claims:
        failures.append(f"{n_bad_claims} documented number(s) not reproduced")
    v = verdicts[JUDGED]
    print(f"P-155 verdict for the judged model ({JUDGED}, P-156 (4)): {v}; documented (P-158): Stop -> "
          f"{'reproduced' if v == 'Stop' else 'NOT reproduced'}")

    # committed outputs of the original analysis (compared, not used)
    print("committed outputs of the original G3 analysis (compared only):")
    n_out = 0
    b0s = summaries[B0].get("b0", {})
    exp_b0 = {"scored": stats[B0]["scored"], "void_starts": stats[B0]["void"], "g2_pass": stats[B0]["recorded_pass"]}
    got_b0 = {k: b0s.get(k) for k in exp_b0}
    b0_fail_keys = sorted(int(k) for k in (b0s.get("fail_reasons") or {}))
    ok = got_b0 == exp_b0 and b0_fail_keys == stats[B0]["fail_seeds"]
    n_out += not ok
    print(f"  [{'OK' if ok else 'NO'}] {ARMS[B0][0]}/summary.json b0 {got_b0}, failing seeds match: "
          f"{b0_fail_keys == stats[B0]['fail_seeds']}")
    for arm in pairs:
        s, st, pr, an = summaries[arm], stats[arm], pairs[arm], analyses[arm]
        rec_fail = sorted(r["seed"] for r in recs[arm].values() if r["status"] == "scored" and not r["recorded_pass"])
        ok1 = (s.get("scored"), s.get("void"), s.get("g2_pass"), sorted(s.get("fail_seeds") or []), s.get("errors")) \
            == (st["scored"], st["void"], st["recorded_pass"], rec_fail, [])
        ap = an.get("paired", {})
        mine = (pr["pairs"], pr["a"], pr["b"], pr["c"], pr["d"])
        theirs = (ap.get("pairs"), ap.get("a_both_pass"), ap.get("b_b0_fail_pilot_pass"),
                  ap.get("c_b0_pass_pilot_fail"), ap.get("d_both_fail"))
        p_ok = isinstance(ap.get("mcnemar_p"), (int, float)) and math.isclose(ap["mcnemar_p"], pr["p"], rel_tol=1e-9)
        per_seed = {e["seed"]: (e.get("b0_pass"), e.get("pilot_pass")) for e in ap.get("per_seed") or []
                    if e.get("b0_status") == "scored" and e.get("pilot_status") == "scored"}
        my_seed = {sd: (recs[B0][sd]["pass_rule"], recs[arm][sd]["pass_rule"]) for sd in SEEDS
                   if recs[B0][sd]["status"] == "scored" and recs[arm][sd]["status"] == "scored"}
        ok2 = mine == theirs and p_ok and per_seed == my_seed
        n_out += (not ok1) + (not ok2)
        print(f"  [{'OK' if ok1 else 'NO'}] {arm} eval summary.json: scored {s.get('scored')}, void {s.get('void')}, "
              f"g2_pass {s.get('g2_pass')}, fail seeds match {sorted(s.get('fail_seeds') or []) == rec_fail}")
        print(f"  [{'OK' if ok2 else 'NO'}] {arm} analysis summary.json: (pairs, a, b, c, d) {theirs}, p "
              f"{ap.get('mcnemar_p')}, per-seed pass/fail equal: {per_seed == my_seed}")
    if n_out:
        failures.append(f"{n_out} committed output(s) differ from the recount")

    # 5. anchors
    missing_anchor = [(p, q) for p, q in ANCHORS if q not in texts[p]]
    print(f"document anchors: {len(ANCHORS) - len(missing_anchor)} of {len(ANCHORS)} quotes found "
          f"({DOC_LOG.as_posix()}, {DOC_G3.as_posix()}, {DOC_B0.as_posix()})")
    for p, q in missing_anchor:
        print(f"  missing in {p.as_posix()}: {q[:120]!r}")
    if missing_anchor:
        failures.append(f"{len(missing_anchor)} document anchor(s) missing")

    if a.full:
        print("per seed (B0 / pilot1_30k / pilot1_50k / pilot2_10k..40k / pilot2_final; P pass, f fail, v void):")
        for sd in SEEDS:
            row = []
            for arm in ARMS:
                r = recs[arm][sd]
                row.append("v" if r["status"] == "void" else ("P" if r["pass_rule"] else "f"))
            print(f"  {sd} {' '.join(row)}")

    print("limits: B0 and pilot-1 records carry G2's verdict and fail reasons only, so their pass/fail is G2's "
          "recorded classification (checked for consistency, not re-derived); G2's integrity, magnet and start checks "
          "are in no G3 record")

    git_missing = False
    if a.skip_git_check:
        print("git check of the inputs: SKIPPED (--skip-git-check)")
    else:
        gc = git_check(repo)
        if gc["error"]:
            git_missing = True
            print(f"git check of the inputs: cannot run: {gc['error']}")
        else:
            print(f"git check of the inputs at HEAD {gc['head'][:12]}: {len(input_paths())} files; not tracked "
                  f"{len(gc['not_tracked'])}; uncommitted or untracked {len(gc['untracked_or_dirty'])}")
            for x in (gc["not_tracked"] + gc["untracked_or_dirty"])[:20]:
                print(f"    {x}")
            for p, c in gc["provenance"].items():
                print(f"  last commit touching {p}: {c}")
            if gc["not_tracked"] or gc["untracked_or_dirty"]:
                failures.append("inputs differ from the committed records")

    after = snapshot(g3)
    changes = snapshot_changes(before, after)
    print(f"no-write check of {G3_DIR.as_posix()}: " + ("OK, nothing changed" if not changes else
                                                        f"FAILED, {len(changes)} change(s)"))
    for c in changes[:20]:
        print("  " + c)
    if changes:
        failures.append("the G3 folder changed during the run")
    rss = peak_rss_mb()
    print(f"wall {time.time() - t0:.1f} s" + (f"; peak RSS {rss:.0f} MB" if rss is not None else ""))
    if failures:
        code = EXIT_DIFF
    elif git_missing:
        code = EXIT_MISSING
    else:
        code = EXIT_SAME
    if failures:
        print(f"G3 closure re-check: FAIL ({'; '.join(failures)})")
    elif git_missing:
        print("G3 closure re-check: INCOMPLETE (every other check passed; the git check could not run: rerun where "
              "git works, or with --skip-git-check and say it was skipped)")
    else:
        print("G3 closure re-check: PASS")
    print(f"exit {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
