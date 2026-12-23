"""Pilot selection for the D58 copies of D51's offline (records-only) RCA scripts (gap G-8 of
docs/G4_AFTER_PR3_RUNBOOK.md). NO simulation: these scripts read finished pilot records and write small tables.

The six analysis scripts in this folder are copies of experiments/D51_pr2_rca/{extract_tables, history_scan,
closure_settle, closure_pose, turn_pose, analyse}.py (branch g4-pr2-rca, last changed in baeb035; D51 itself is not
edited). D51 hard-wires the PR2 record folder, the PR2 trial ids and the label "PR2"; here they come from this module:

  D58_PILOT        PR2 (default) or PR3; the label written in the tables' `set` column and the summary keys
  D58_TRIALS       comma-separated trial ids (default: PR2 the six finished records s28151-s28156, as D51's default;
                   PR3 the whole block s28163-s28172); sorted, duplicates refused, ids outside the pilot's range refused
  D58_RESULTS      record folder (default: the main tree's pilot_r2/run/results/PR2 or pilot_r3/run/results/PR3)
  D58_OUT          output folder; tables/ and results/ are written inside it (default: <this folder>/out/<label>)
  D58_PILOT_DONE   marker for a record folder with no `pilot_r2`/`pilot_r3` path component (synthetic test folders
                   only; for a real pilot folder the marker is always <...>/pilot_rN/logs/PILOT_DONE and this
                   variable is ignored, so it cannot open real records early)
  D58_RUN_ENDED    PR3 only (review finding 8; added 2026-12-22 after PR3 launched, before any PR3 record was read):
                   a run-ended declaration written by tools/post_pr3.sh --declare-ended (run_ended.py checks it),
                   accepted in place of a missing PR3 PILOT_DONE for an interrupted or abandoned run
  D58_PROC         PR3 only (ruling V8; added 2026-12-23 after PR3's start 2 was killed, before any PR3 record was
                   opened): the /proc folder of the runner-process check (default /proc; tests: a fabricated one).
                   A PR3 PILOT_DONE that exists is no proof alone: run_ended.pilot_ended also needs the highest
                   start log's "start<k> exit N" line and no runner process (PILOT_DONE stays after a manual resume)
  D58_D10, D58_HISTORY_ROOTS (os.pathsep-separated), D58_G2   test overrides of the D10 records, the development
                   history roots and the G2 scored records (defaults: exactly D51's inputs)

Guards (exit 2 with "REFUSED: ...", before any record is opened):
  * trial ids: PR2 s28151-s28199 without the PR3 block s28163-s28172 (D51 accepted those), PR3 s28163-s28172.
  * PR3: the PR3 marker (pilot_r3/logs/PILOT_DONE, existence only, never read) must exist, for every trial list.
    PR3 trial ids (s28163-s28172) are refused in PR2 mode and PR2 ids in PR3 mode.
  * PR2: a trial outside the six finished records needs pilot_r2/logs/PILOT_DONE (as D51's run_offline.sh).
  * the output folder must not lie under a `pilot_r2` or `pilot_r3` path component (nothing is written there).
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[2]                                  # this worktree (D51: experiments/D51_pr2_rca -> parents[1])
MAIN = Path("/mnt/c/dev/Rubiknetic")                  # main tree, read only
E9 = MAIN / "experiments/E9_scored_g4"
D10_DIR = E9 / "pilot_d10/run/results/D10"
D10_TRIALS = [f"s{s}" for s in range(28145, 28151)]

PILOTS = {
    "PR2": {"results": E9 / "pilot_r2/run/results/PR2", "pilot_dir": "pilot_r2",
            "seeds": [s for s in range(28151, 28200)   # D51 run_offline.sh: PR2 seeds and their compile draws,
                      if not 28163 <= s <= 28172],     # minus the PR3 block (D51 accepted it; refused here)
            "default": [f"s{s}" for s in range(28151, 28157)],   # P-203: the six finished records (D51 default)
            "open_without_done": {f"s{s}" for s in range(28151, 28157)}},
    "PR3": {"results": E9 / "pilot_r3/run/results/PR3", "pilot_dir": "pilot_r3",
            "seeds": range(28163, 28173),             # P-208 (2); make_trials.py PR3_SEEDS
            "default": [f"s{s}" for s in range(28163, 28173)],
            "open_without_done": set()},              # nothing before PR3's PILOT_DONE
}
PILOT_DIRS = ("pilot_r2", "pilot_r3")


class Refused(SystemExit):
    def __init__(self, msg: str):
        print(f"REFUSED: {msg}", file=sys.stderr)
        super().__init__(2)


@dataclass(frozen=True)
class Config:
    label: str
    results: Path
    trials: list
    out: Path
    pilot_done: Path | None
    d10: Path
    d10_trials: list
    history_roots: list
    g2: Path

    @property
    def tables(self) -> Path:
        return self.out / "tables"

    @property
    def results_dir(self) -> Path:
        return self.out / "results"


def marker_for(results: Path, env: dict) -> Path | None:
    """PILOT_DONE marker that guards `results`: <...>/pilot_rN/logs/PILOT_DONE for a folder under a pilot_rN
    component (fixed, not overridable); else D58_PILOT_DONE (synthetic folders), or None if that is unset."""
    parts = results.parts
    for i in range(len(parts) - 1, -1, -1):
        if parts[i] in PILOT_DIRS:
            return Path(*parts[:i + 1]) / "logs" / "PILOT_DONE"
    v = env.get("D58_PILOT_DONE")
    return Path(v) if v else None


def parse_trials(raw: str | None, label: str) -> list:
    p = PILOTS[label]
    if raw is None or raw == "":
        return list(p["default"])
    ids = [t for t in raw.replace(" ", ",").split(",") if t]
    if not ids:
        raise Refused("an empty trial list was given")
    bad = [t for t in ids if not (len(t) == 6 and t[0] == "s" and t[1:].isdigit() and int(t[1:]) in p["seeds"])]
    if bad:
        lo, hi = p["seeds"][0], p["seeds"][-1]
        raise Refused(f"trial(s) {bad} are not {label} trial ids s{lo}-s{hi}"
                      + (" without the PR3 block s28163-s28172" if label == "PR2" else ""))
    dup = sorted({t for t in ids if ids.count(t) > 1})
    if dup:
        raise Refused(f"duplicate trial(s): {dup}")
    return sorted(ids)


def resolve(env: dict | None = None) -> Config:
    env = dict(os.environ) if env is None else env
    label = env.get("D58_PILOT") or "PR2"
    if label not in PILOTS:
        raise Refused(f"D58_PILOT={label!r}: must be one of {sorted(PILOTS)}")
    trials = parse_trials(env.get("D58_TRIALS"), label)
    results = Path(env["D58_RESULTS"]) if env.get("D58_RESULTS") else PILOTS[label]["results"]
    other = [k for k in PILOT_DIRS if k != PILOTS[label]["pilot_dir"] and k in results.parts]
    if other:
        raise Refused(f"{label} mode with a record folder under {other[0]}/: {results}")
    out = Path(env["D58_OUT"]) if env.get("D58_OUT") else HERE / "out" / label
    if any(k in out.resolve().parts for k in PILOT_DIRS) or any(k in out.parts for k in PILOT_DIRS):
        raise Refused(f"output folder {out} lies under pilot_r2/ or pilot_r3/ (nothing is written there)")
    marker = marker_for(results, env)
    need = sorted(set(trials) - PILOTS[label]["open_without_done"])
    if need:
        if marker is None:
            raise Refused(f"trial(s) {need} need a PILOT_DONE marker and none applies to {results}")
        decl = env.get("D58_RUN_ENDED") if label == "PR3" else None
        if decl or not marker.exists():               # existence check only; the marker is never read
            if not decl:
                raise Refused(f"trial(s) {need}: {marker} does not exist ({label} has not ended)")
            sys.path.insert(0, str(HERE))
            import run_ended
            try:
                d = run_ended.check(decl, marker.parent)   # the marker's logs folder (second review, finding 2)
            except run_ended.NotDeclared as e:
                raise Refused(f"trial(s) {need}: D58_RUN_ENDED is not valid ({marker} "
                              f"{'exists' if marker.exists() else 'does not exist'}): {e}")
            print(run_ended.describe(d, decl), file=sys.stderr)
            marker = Path(decl)
        elif label == "PR3":                          # ruling V8 (2026-12-23): PILOT_DONE alone is no proof
            sys.path.insert(0, str(HERE))
            import run_ended
            ok, why = run_ended.pilot_ended(marker.parent, env.get("D58_PROC") or "/proc")
            if not ok:
                raise Refused(f"trial(s) {need}: {marker} exists but PR3 has not ended (ruling V8): {why}")
    hist = env.get("D58_HISTORY_ROOTS")
    roots = ([Path(x) for x in hist.split(os.pathsep) if x] if hist else
             [WT / "experiments/D26_handoff_pilot", WT / "experiments/D28_g4_planner", D10_DIR])
    return Config(label=label, results=results, trials=trials, out=out, pilot_done=marker,
                  d10=Path(env["D58_D10"]) if env.get("D58_D10") else D10_DIR, d10_trials=list(D10_TRIALS),
                  history_roots=roots,
                  g2=Path(env["D58_G2"]) if env.get("D58_G2") else WT / "experiments/E8_scored_g2/results")


def sets(cfg: Config) -> dict:
    """D51's SETS: {label: (record folder, trials), "D10": (...)} in D51's order."""
    return {cfg.label: (cfg.results, cfg.trials), "D10": (cfg.d10, cfg.d10_trials)}
