# Proposal: the minimal `seq_tour.py` change for the G4 scored runner (NOT APPLIED)

**Status (2026-12-10): APPLIED under P-185 on branch p185-seqtour; bitwise clean-path regression and indep_check pending.**

**Status: `PROPOSAL`, not applied.** `experiments/D28_g4_planner/seq_tour.py` is unchanged. This file only describes the
change. It was written while a verification chain was running from the D28/D26/D18 files, so nothing under those
folders was edited. Applying the change needs the user's approval and the checks in "Before use" below.

- Basis: `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` §7.1 (`FACT`, code): "`seq_tour.py` writes its record with
  `write_text` and refuses seeds outside 29875-29899 and 28100-28199 (`SEEDS_OK`). Both need changes before a scored
  run." Also §10 item 3 ("the `seq_tour.py` seed guard").
- Target: `seq_tour.py` at HEAD `874558e` (blob `83dbfa63`, last changed in `9fa5483`). `git apply --check` of the diff
  below passed on a scratch copy of that blob. The working copy has CRLF line endings and the index has LF, so the
  diff uses LF.

## What the runner needs (`experiments/E9_scored_g4/run.py`, class `SeqTourExecutor`)
1. **An in-process entry that writes nothing.** The runner calls the tour in its spawned worker (one tour per process,
   §7.3). It gets back the record dict and the arrays. The parent then writes the arrays, the record and the ledger
   line (temporary file, fsync, `os.link`; §7.1). `seq_tour.run` already returns the record with `_trace` and
   `_signals` attached. `main` pops them and writes three files with `np.savez_compressed` / `write_text`. The new
   `scored_tour` does the same pop and returns `(record, {"trace": {"tr", "phases"}, "signals": {...}})`, which are
   the same arrays `main` stores in `trace_<tag>.npz` and `signals_<tag>.npz`.
2. **The load-error phase flag (§7.3).** An exception before the first control step is a load error: it is retried at
   most 3 times, then the run is interrupted. G2 read `two_arm.SIM_STARTED` through `trials.reset_phase` /
   `simulation_started`. `seq_tour` gets the same two functions on `TA` (= `HO.TA`, the `two_arm` module).
3. **A seed guard that accepts the manifest's scored seeds only under the runner.** `SEEDS_OK` stays as it is. A new
   module set `SCORED_SEEDS`, empty by default, is filled only by `scored_tour(scored_seeds=...)`. `scored_tour`
   refuses to fill it unless the process carries the runner's worker marker `E9_SCORED_G4_RESULTS` in its environment.
   The runner sets that marker for its spawned workers only, and uses it to find leftover workers on a resume. `main`
   never fills `SCORED_SEEDS`, so `python seq_tour.py --seed <scored seed>` still fails its assertion. The guard
   failing is an `AssertionError` before the first control step, so the runner treats it as a load error. That
   interrupts the run and is never recorded as a trial.

Fault and hold handling is unchanged: `scored_tour` sets the module globals `FAULT` / `FAULT_OP` as `main` does.
`REZERO`, `RECENTRE` and `FUSE` keep their module defaults, which are `main`'s defaults.

## Diff (unified; not applied)
```diff
--- a/experiments/D28_g4_planner/seq_tour.py
+++ b/experiments/D28_g4_planner/seq_tour.py
@@ -42,6 +42,7 @@
 
 import argparse
 import json
+import os
 import sys
 import time
 import traceback
@@ -56,6 +57,8 @@
 HERE = Path(__file__).resolve().parent
 SIM_QB_PRE = np.array([0.2074, -0.2843, -0.2552, 0.0065, 3.1021, 1.2863, -0.0598])   # turn_plan.py (B's +x pre-grasp)
 SEEDS_OK = ((29875, 29899), (28100, 28199))          # used reserve (P-173), fresh block (P-174); 28128-28199 for G4 3c (P-180)
+SCORED_SEEDS: frozenset = frozenset()               # G4 scored seeds: set only by scored_tour (E9 runner worker)
+RUNNER_ENV = "E9_SCORED_G4_RESULTS"                # set by experiments/E9_scored_g4/run.py in its workers only
 TRANSIT_RATE = 0.8
 CARRY_T = 6.0                                        # s, A's carry (joint path from the plan)
 APPROACH = TA.APPROACH
@@ -74,7 +77,7 @@
 
 
 def run(seed: int, hold: str, plan_path: str, stop_after: int = 10 ** 6) -> dict:
-    assert any(lo <= seed <= hi for lo, hi in SEEDS_OK), seed
+    assert any(lo <= seed <= hi for lo, hi in SEEDS_OK) or seed in SCORED_SEEDS, seed
     plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
     assert plan.get("fail") is None and plan.get("ops"), ("compiled plan failed or empty", plan.get("fail"))
     ops = plan["ops"]
@@ -914,6 +917,41 @@
     return rec
 
 
+def reset_phase() -> None:
+    """E9 runner: clears two_arm's first-control-step flag before each attempt (load-error rule, draft §7.3)."""
+    TA.SIM_STARTED = False
+
+
+def simulation_started() -> bool:
+    """E9 runner: True once the first control step ran (set by two_arm's ctrl_step)."""
+    return bool(TA.SIM_STARTED)
+
+
+def scored_tour(seed: int, hold: str, plan_path: str, fault: str | None = None, fault_op: int | None = None,
+                scored_seeds=None) -> tuple[dict, dict]:
+    """E9 runner entry, called in the runner's spawned worker (one tour per process). Runs `run` with the module
+    defaults (REZERO, RECENTRE, FUSE as main's defaults) and returns (record, arrays) without writing any file: the
+    runner writes the record and the .npz files (temporary file, fsync, os.link) and ledgers them.
+    `scored_seeds` (the manifest's scored seeds) widens the seed guard only inside a runner worker (RUNNER_ENV set);
+    `main` never sets it, so the command line keeps the development guard SEEDS_OK."""
+    global FAULT, FAULT_OP, SCORED_SEEDS
+    if scored_seeds is not None:
+        if not os.environ.get(RUNNER_ENV):
+            raise RuntimeError("scored seeds are accepted only in an E9 runner worker")
+        SCORED_SEEDS = frozenset(int(s) for s in scored_seeds)
+    if (fault is None) != (fault_op is None):
+        raise ValueError("fault and fault_op go together")
+    FAULT, FAULT_OP = fault, fault_op
+    rec = run(seed, hold, plan_path)
+    tr, sig = rec.pop("_trace", None), rec.pop("_signals", None)
+    arrays = {}
+    if tr is not None:                               # as main: trace_<tag>.npz holds tr and phases
+        arrays["trace"] = {"tr": tr, "phases": np.array(HO.PHASES)}
+    if sig is not None:                              # as main: signals_<tag>.npz holds the monitor's export
+        arrays["signals"] = dict(sig)
+    return rec, arrays
+
+
 def main() -> None:
     ap = argparse.ArgumentParser()
     ap.add_argument("--seed", type=int, required=True)
```

## What does not change (`INFERENCE` from reading the code; to be verified)
- No controller, monitor, audit or plan-handling line changes. `run` gains one alternative in its first assertion, and
  `SCORED_SEEDS` is empty unless `scored_tour` fills it. `INFERENCE`: development and clean-path tours run
  bit-identically. This must be **verified** (see below); it is not established by this file.
- `main` and the files it writes are unchanged. Development use (`--seed`, `--fault`, `--out`) is unaffected.
- No new noise draw, no new read of cube state.

## Before use (`PROPOSAL`; as P-184 (4))
1. Apply only after the running verification chain has finished, and with the user's approval.
2. Bitwise clean-path regression (`cmp_prefix.py`) against the committed records, `indep_check.py`, and the existing
   static tests, all rerun at the patched code.
3. A scene test (`G2_REQUIRE_SCENE=1`; it builds a scene, so it is not run here): `reset_phase()` clears the flag, and
   constructing `FR.FreshArm` through `run` sets `simulation_started()`. This checks that `HO.TA` is the same
   `two_arm` module object whose `ctrl_step` sets `SIM_STARTED`. `INFERENCE` from the code: `seq_tour.TA` is
   `handoff.TA`. That the B1c `FreshArm` chain (`fresh_run` → `sq_run` → `of_run`) steps through that module's
   `TwoArm.ctrl_step` is **not verified**.
4. A guard test: `scored_tour(seed=<scored seed>, scored_seeds=None)` and the command line with a scored seed both
   fail the assertion before any step. `scored_tour(..., scored_seeds=[...])` without `E9_SCORED_G4_RESULTS` raises.
5. A record-key test: no key of `run`'s record collides with the runner's metadata fields (`experiment`, `trial_id`,
   `spec`, `scored`, `smoke`, `manifest_commit`, `start_head`, `start_k`, `draw_seed`, `replacement_r`,
   `plan_sha256`, `runner`). The runner turns a collision into a failing record. A read of `run`'s record keys found
   none.
6. The runner's `SeqTourExecutor.artifact_paths` hashes the magnet table found the way G2 found it
   (`TA.H.R.magnet_params_for({})`, `TA.H.M4.table_path`). Whether G4's start code uses the same magnet parameters
   must be checked by the opened-files coverage test (draft §2, §10 item 3).
7. Add `seq_tour.py`'s new functions to the static controller-blindness test of §7.7. `scored_tour` reads no cube
   state, but the test should pin that.
