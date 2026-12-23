"""Compute-cap projection from a pilot's measured tour walls (PROPOSAL tool; stdlib only, read-only, no MuJoCo).

Written 2026-12-22 (UTC) after PR3 launched and before any PR3 record was read, for review finding 5
(docs/REVIEW_FREEZE_FIXES_2026-12-22.md, question 7, option B) and the draft row in docs/ROWS_AFTER_PR3_DRAFT.md
section 4b. The cap decision it feeds is the user's (it amends P-187 #18 a) and is settled BEFORE the freeze commit.

What it computes (`INFERENCE` for the projection; the inputs are `FACT` from the records):
  m          = mean `wall_s` of the pilot's full tours (safe_stop is None and ops_completed == len(ops)), in hours;
               `wall_s` is wall time, as run.py's compute line counts it (from the last load attempt to the end);
  scored     = 22 x m (20 clean G4-1 tours + 2 TF1 tours, PREREG section 4 with P-211 (a)) + the 8 stopped fault
               tours, 3.4-5.7 h at PR2's mean (runbook P14, readiness table), scaled by m / PR2's mean;
  total      = D10_COMPUTE_H 8.95 h + scored (low, high).
Rule (option B as drafted): if total (high) < 100 h, COMPUTE_CAP_H stays 120 h; otherwise it becomes
8.95 h + 1.5 x scored (high), rounded up to a multiple of 10 h. "The projection" in the rule is read as the scored
run's projection without D10, because D10's 8.95 h is added separately.

Usage (WSL, the project venv, from the repository root):
  python -B tools/compute_cap_projection.py --pilot PR2            # the committed PR2 records (test basis)
  python -B tools/compute_cap_projection.py --pilot PR3 [--json F] # refused unless pilot_r3/logs/PILOT_DONE exists
PR3 mode checks, before it opens pilot_r3/run, that PR3 has ended (ruling V8, added 2026-12-23 after PR3's start 2 was
killed and before any PR3 record was opened): PILOT_DONE exists, the highest pilot_r3/logs/start<k>.log has its
"start<k> exit N" line (the only lines of pilot_r3/logs read) and no runner process is alive (D58 run_ended.py
pilot_ended; PILOT_DONE alone stays from start 2 while the manual resume runs).
Lost attempts (V8): s28165's first attempt was lost when start 2 was killed (2026-12-23T00:57:19Z); it left no record,
so its time is in no wall_s and is not counted; the s28165 record must come from a start k >= 3 (its start_k), else
the tool refuses. The output says so (lost_attempts).
It accepts exactly the pilot's own records (PR2 s28151-s28160, PR3 s28163-s28172), each once, and refuses anything
else. It prints aggregates only (number of full tours, mean, min and max wall): no per-tour result.
Exit codes: 0 printed; 2 refused (guard, missing or extra record, unusable record).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

D10_COMPUTE_H = 8.95
CAP_NOW_H = 120.0
DECIDE_BELOW_H = 100.0
FULL_TOURS = 22                     # 20 clean + 2 TF1, all c1
STOPPED_FAULT_H_AT_PR2 = (3.4, 5.7)  # the 8 stopped fault tours at PR2's mean wall (runbook P14, readiness table)
PR2_MEAN_FULL_WALL_S = 78279.0 / 9   # FACT: PR2's 9 full tours (pr2_pilot_final.md section c), 8697.7 s = 2.416 h
PILOTS = {
    "PR2": ("experiments/E9_scored_g4/pilot_r2", range(28151, 28161), None),
    "PR3": ("experiments/E9_scored_g4/pilot_r3", range(28163, 28173), "logs/PILOT_DONE"),
}
PROC = "/proc"                      # ruling V8: the runner-process check (tests: a fabricated folder)
# ruling V8: attempts lost at an unplanned stop; the record must come from a start k >= the given one
LOST_ATTEMPTS = {"PR3": {"s28165": (3, "first attempt lost when start 2 was killed at 2026-12-23T00:57:19Z (ruling "
                                       "V8); it left no record, so its time is in no wall_s and is not counted; only "
                                       "the start-3 re-run's record counts (its wall_s from its last load attempt)")}}


class Refused(Exception):
    pass


def walls(repo: Path, pilot: str) -> list[float]:
    folder, seeds, guard = PILOTS[pilot]
    base = repo / folder
    if guard is not None and not (base / guard).exists():
        raise Refused(f"{folder}/{guard} does not exist: {pilot} has not ended; nothing under {folder}/run is read")
    if guard is not None:                                       # ruling V8: PILOT_DONE alone is no proof of the end
        ok, why = _run_ended(repo).pilot_ended(base / "logs", PROC)
        if not ok:
            raise Refused(f"{folder}/{guard} exists but {pilot} has not ended (ruling V8): {why}; nothing under "
                          f"{folder}/run is read")
    lost = LOST_ATTEMPTS.get(pilot, {})
    rdir = base / "run" / "results" / pilot
    want = {f"s{s}.json" for s in seeds}
    have = {p.name for p in rdir.glob("s*.json")} if rdir.is_dir() else set()
    if have != want:
        raise Refused(f"{pilot}: expected exactly {len(want)} records s{seeds.start}-s{seeds.stop - 1}; "
                      f"missing {sorted(want - have)}, extra {sorted(have - want)}")
    out = []
    for name in sorted(want):
        try:
            d = json.loads((rdir / name).read_text(encoding="utf-8"))
            if d.get("experiment") != pilot or d.get("trial_id") != name[:-5]:
                raise Refused(f"{name}: experiment/trial_id {d.get('experiment')}/{d.get('trial_id')} is not {pilot}")
            if name[:-5] in lost and not (isinstance(d.get("start_k"), int) and d["start_k"] >= lost[name[:-5]][0]):
                raise Refused(f"{name}: start_k {d.get('start_k')!r}, not a re-run from start >= "
                              f"{lost[name[:-5]][0]} (ruling V8: its first attempt was lost)")
            full = d["safe_stop"] is None and d["ops_completed"] == len(d["ops"])
            w = float(d["wall_s"])
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise Refused(f"{name}: unusable record ({e})") from e
        if not math.isfinite(w) or w <= 0:
            raise Refused(f"{name}: wall_s {w} is not a positive number")
        if full:
            out.append(w)
    if not out:
        raise Refused(f"{pilot}: no full tour, so no wall to project from")
    return out


def _run_ended(repo: Path):
    """experiments/D58_pr3_rca/tools/run_ended.py of THIS tree (not of --repo)."""
    import importlib.util
    p = Path(__file__).resolve().parents[1] / "experiments" / "D58_pr3_rca" / "tools" / "run_ended.py"
    spec = importlib.util.spec_from_file_location("d58_run_ended", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def projection(full_walls_s: list[float]) -> dict:
    m_s = sum(full_walls_s) / len(full_walls_s)
    m_h = m_s / 3600.0
    scale = m_s / PR2_MEAN_FULL_WALL_S
    scored = [FULL_TOURS * m_h + f * scale for f in STOPPED_FAULT_H_AT_PR2]
    total = [D10_COMPUTE_H + x for x in scored]
    keep = total[1] < DECIDE_BELOW_H
    cap = CAP_NOW_H if keep else math.ceil((D10_COMPUTE_H + 1.5 * scored[1]) / 10.0 - 1e-9) * 10.0
    return {"n_full_tours": len(full_walls_s), "mean_full_wall_h": round(m_h, 4),
            "min_full_wall_h": round(min(full_walls_s) / 3600.0, 4),
            "max_full_wall_h": round(max(full_walls_s) / 3600.0, 4),
            "ratio_to_pr2_mean": round(scale, 4),
            "scored_projection_h": [round(x, 2) for x in scored],
            "total_with_d10_h": [round(x, 2) for x in total],
            "total_high_unrounded_h": total[1],          # the rule compares this value, not the rounded one
            "rule": f"total (high) < {DECIDE_BELOW_H:g} h: keep {CAP_NOW_H:g} h; else 8.95 h + 1.5 x scored (high), "
                    "rounded up to 10 h",
            "keep_120": keep, "cap_h": cap,
            "note": "a machine-time trigger, never a result; the user's decision (amends P-187 #18 a), before the freeze"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pilot", choices=sorted(PILOTS), required=True)
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--json", type=Path, help="also write the result here (outside pilot_r2/ and pilot_r3/)")
    a = ap.parse_args(argv)
    if a.json is not None and any(part in ("pilot_r2", "pilot_r3") for part in a.json.resolve().parts):
        print("REFUSED: --json under pilot_r2/ or pilot_r3/", file=sys.stderr)
        return 2
    try:
        res = projection(walls(a.repo, a.pilot))
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    res = {"pilot": a.pilot, **res}
    if LOST_ATTEMPTS.get(a.pilot):
        res["lost_attempts"] = {k: v[1] for k, v in LOST_ATTEMPTS[a.pilot].items()}
    for k, v in res.items():
        print(f"{k}: {v}")
    if a.json is not None:
        a.json.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
