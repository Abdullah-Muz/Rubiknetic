# D51 option tests made ready to run (PROPOSAL; NO OPTION CHOSEN; NONE OF THE MUJOCO TESTS HAS RUN)

> **Status note (2026-12-22, docs-status-sync):** "no option chosen" is out of date: round 3 = c1 holds only (P-208 (2), P-209 to P-212); option A continues on development seeds only (P-208 (3)); the replays are deferred until after PR3 (P-209). Kept as written.

Status: prepared 2026-12-19 while the PR2 pilot was still running. It feeds `OPTION_DESIGNS.md` (options A, B, E) and
`docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md`. **It recommends no option.** The user chooses after the pilot. Every test
below is ready to start once the user has chosen. Each has its pass/fail written here and in its script before any
run.

What ran: only the offline A3 planner check (§1, no MuJoCo) and the unit tests (§7). **No MuJoCo simulation, replay,
compile or rendering ran.** No frozen file was edited in a real worktree. The A2 patch was applied only in a throwaway
WSL-git checkout on the WSL disk. `docs/DECISION_LOG.md` and the master specification were not edited. Tours 7-10,
`pilot_r2/logs/` and anything else under `pilot_r2/` were not read or written. Exceptions, all read-only and outside
the pilot logs: PR2 s28153's record (phase times for Q3), and the compiled plans in
`experiments/D28_g4_planner/results/compiled/`. The plans are pre-launch inputs and carry no outcome.

Labels: `FACT` (read in code, a record or a committed table, or computed from them), `INFERENCE`, `ASSUMPTION`,
`PROPOSAL`.

| # | Test | Informs | Machine time | Pass/fail written in | Status |
|---|---|---|---|---|---|
| 1 | A3 offline coverage (planner only) | A (A3) | 1 h, done | `OPTION_DESIGNS.md` §1.2 A3; `a3_coverage.py` | **RAN** (offline) |
| 2 | A2 encoder-only roll match: s28153 to handoff 7 (on); s28148 to handoff 3 (off, on); check | A (A2); B + A2, E + A2 | 1.3-2.0 h (+0.7-1.2 h optional regression) | `OPTION_DESIGNS.md` §1.2 A2; `option_tests/a2_check.py` | ready, NOT RUN |
| 3 | A1 cage receive | A (A1) | - | - | **not prepared** (§3: why) |
| 4 | E: replay Q3 = s28153 t2 | E | 15-25 min | `replay_pr2_t2.py` | ready, NOT RUN |
| 5 | A3 compile of the orthogonal plans | A (A3) | about 5 min per plan | `a3_compile.py` | ready, NOT RUN; useful only with A1 |
| 6 | X6: three 1e-9 m perturbations of s28151 at TA_t18 (review) | numerical sensitivity of t18's 2.19° | about 1.9-2.8 h | `x_t18_variants.py` (copied from the review) | ready, NOT RUN (§8) |
| 7 | X4: s28151 t18 with the core squared in A's grip (review; **diagnostic-only state edit**) | causes 1 vs 5 at t18 | about 1.9-2.8 h | `x_t18_variants.py` (copied from the review) | ready, NOT RUN (§8) |
| 8 | C5: s28154 t4 (−y half turn) squared (**diagnostic-only state edit**); cheapest MuJoCo test of cause 5 | cause 5 (move type) | about 30-45 min | `x_t18_variants.py`, `OPTION_DESIGNS.md` Revision 1 | ready, NOT RUN (§8) |
| 9 | X7: s28153 k7 squared before H1_7 (review) | cause 2's link to cause 1 | - | review table | **not prepared** (placeholder entry refuses) |
| 10 | Q4: replay of s28157 t8 (L2, +x half turn; added after PR2 ended) | causes 1 vs 5 at t8; base state for C5b | about 53-79 min | `analyse_replay.py` (P4a, P4b) | ready, NOT RUN (§9) |
| 11 | C5b: s28157 t8 squared (**diagnostic-only state edit**; added after PR2 ended) | cause 1 vs a +x half-turn push | about 55-80 min | `x_t18_variants.py` | ready, NOT RUN (§9) |

Revision 1 (2026-12-20, after the independent review and X1-X3; `OPTION_DESIGNS.md` "Revision 1"): rows 6-9 added;
test 2's predicted apertures are now `ASSUMPTION` (its pass/fail C1-C4 is unchanged); the A3/A4 in-tour pass line is
< 1.3° (was < 1.0°); the A1 in-tour test (c) no longer separates causes 1 and 5.

---

## 1. A3: offline coverage of orthogonal-pad-axis receives (RAN; no MuJoCo)

`a3_coverage.py` is new and offline: D28 `planner.plan`'s layered Dijkstra over the D22 graph, with one added cost
term per parallel receive. `planner.py` was not edited.
- A receive is parallel when holder and receiver pad normals share a world axis, as in `option_numbers.py` S2.
- Output: `results/a3_coverage.json`, log `results/a3_coverage.log`.
- Run: 1512 s, 51 MB, one process.

**Check** (`FACT`): with no penalty, the re-implementation reproduces the `plan_cost` of all 18 compiled PR2 (12) and
D10 (6) plans exactly.

**Results** (`FACT`, computed). The baseline is the D28 planner on the edge set PR2 was compiled on ("pilot": run
edges plus greedy ranks 1-4 and 7).

| Edge set | Variant | Plannable | Handoffs per tour, mean (Δ vs D28 planner) | Orthogonal receives | Pre-stated A3 verdict |
|---|---|---|---|---|---|
| pilot | D28 planner (base) | 1000/1000 | 17.11 | 70.9 % (every parallel one is a B receive) | - |
| pilot | tie-break: fewest parallel at equal handoffs | 1000/1000 | 17.11 (+0.00; +0.13 reorients) | 72.5 % | BETWEEN (< 80 %) |
| pilot | max: fewest parallel first | 1000/1000 | 19.02 (+1.91) | 79.8 % | BETWEEN (< 80 %; close to the +2 fail edge) |
| all D22 coax edges | base | 1000/1000 | 11.65 (−5.46) | 71.9 % | - |
| all D22 coax edges | tie / p05 / max (identical) | 1000/1000 | 11.65 (−5.46) | **100 %** | **PASS** (both references) |
| all D22 coax edges | tienew: fewest uses of non-pilot edges next | 1000/1000 | 11.65 (−5.46; reorients 4.68 vs 5.16) | 100 % | PASS |

**The PR2 and D10 tours** (12 compiled PR2 plans, 6 D10 plans; draws 528151-528162 and 528145-528150):
- As compiled, PR2 had 59 of 192 receives parallel (69.3 % orthogonal), all at B receives
  (`COAX-p97:n-x:y+y` → `COAX-c1:n+x:y+y`). D10 had 23 of 86 parallel (73.3 % orthogonal).
- **Pilot edge set:**
  - PR2: the tie-break removes 1 of the 59 parallel receives at no extra handoff. "max" removes 14, leaving 45 of 224
    (80 % orthogonal), at +2.67 handoffs per tour (about +17 min of machine time per tour at planner `WALL_S` = 375 s per handoff).
  - D10: the tie-break reaches 16 of 86 parallel (81 % orthogonal) at +1 reorient per tour.
- **All D22 coax edges:** every receive is orthogonal in every PR2 and D10 tour, with 4.5 fewer handoffs per PR2 tour
  (11.5 vs 16.0) and 2.7 fewer per D10 tour. Every plan uses edges outside the pilot set: 41 distinct for PR2, 33 for
  D10, 123-136 across the 1000 draws.

**Reading** (`INFERENCE`):
- Inside the compiled-and-run edge set, A3 cannot reach the pre-stated 80 % without about +2 handoffs per tour. The
  likely bottleneck is that, within that set, the B receive used before B's turns has no orthogonal alternative at equal cost; every parallel receive in the pilot set is a B receive.
- The pre-stated PASS is met only on the full D22 graph, and that graph's checks are **static only**: no dynamics,
  and reorient paths are not checked (planner docstring).
- Every one of those plans needs edges that were never compiled or run. Ranks 5 and 6 are not in the pilot set, and edge 5 was excluded
  on purpose (P-183 D1, as cited in `OPTION_DESIGNS.md` A5). So "PASS" here means static
  feasibility, not an executable or validated tour.
- The next step would be the compile (`a3_compile.py`, MuJoCo, about 5 min per plan, NOT RUN) and then the dynamic
  checks of the new edges.
- `OPTION_DESIGNS.md` S3 also found that orthogonal receives alone squared nothing in PR2/D10. A3 is useful only
  together with A1, which is not prepared (§3).
- The variant set was not fixed before this run, so these figures are exploratory. Tie, p05 and max gave identical
  results on the full graph.

**Compile command, prepared, NOT RUN** (needs the plain checkout with `third_party_cad`, one MuJoCo job at a time):
`OMP_NUM_THREADS=1 PYTHONPATH=src python -B /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/a3_compile.py --seeds 528153 --variant tienew --set all --keep /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/a3_compiled`
- Run it from the root of `~/rubiknetic_optiontests/code_plain`. `a3_compile.py` imports D28 from the checkout it
  runs in.
- About 5 min per seed. `tienew` is the variant with the fewest new edges.

---

## 2. A2: receiver orientation matched to the giver from joint encoders only (PREPARED, NOT RUN)

**Change** (`PROPOSAL`): `patches/A2_receiver_roll_match.patch`.
- It applies to `seq_tour.py` at `2276c24`, which is identical at `f35af53` and at main `c1f4151` (`FACT`:
  `git diff` of `seq_tour.py` and the static test between those commits is empty). It also extends
  `tests/test_d28_seq_tour_static.py`.
- The pure math is in the new package `experiments/D52_receive_squaring/a2_match.py`, which follows the frozen-paths
  rule (new modules go in new packages).
- Off by default (`A2_MATCH = "off"`). With off, no step, no RNG draw and no record field is added. The only extra
  work is one joint-id lookup.
- `--a2-match b`: at the end of every B receive's P1 (after the pad roll, before H1), B computes
  mis_BA = residual(R_B^T R_A). R_A and R_B are both gripper bodies' orientations from encoder FK (`d.xmat`). This is
  exactly D51 `turn_pose.py`'s cube-independent quantity.
- B then rolls J7 by the component of the correction along its J7 axis (`d.xaxis`, also FK). The loop is closed on its
  own encoders, 2 iterations. A correction above 4° is not acted on; it is recorded.
- `--a2-match ab`: in addition, at every A receive's R1, A's orientation target becomes R_B·Q. R_B is B's measured
  gripper orientation, and Q is the nearest axis-aligned rotation to R_B^T R_grasp. A change above 4° keeps the
  compiled R_grasp.
- The log goes to `handoff_logs[k]["a2"]`. The mode goes to `rec["a2_match"]`.

**Why it does not read the cube** (`FACT`):
- The helpers take only rotation matrices and an axis. `test_a2_match.py` checks by AST that `a2_match.py` names no
  cube-state source, using the static test's forbidden set.
- The patched static test adds `a2_roll_match` to the controller list and checks that every A2 branch tests only
  `A2_MATCH`.
- With the patch applied in the throwaway checkout, the patched static test passed (§7).

**Side effect to note** (`INFERENCE`):
- B's roll correction stays in place until the next receive's correction, or until `two_arm.move` rolls back to
  `roll0` after a turn. A following +x turn therefore starts up to 4° off its former roll.
- This has a precedent: P-170's null-τ roll at H3 already leaves such offsets.

**Jobs** (one at a time; each through `option_tests/option_test.sh`, which builds the throwaway checkout first):

| Job | Command (in checkout `~/rubiknetic_optiontests/code_a2`) | Machine time (`INFERENCE`) |
|---|---|---|
| `a2_s28153_ab` | `seq_tour.py --seed 28153 --hold straddle --plan .../pilot_r2/seq_528153.json --stop-after 7 --a2-match ab --out out/optiontests/a2_s28153_ab --tag a2_s28153_ab` | 43-70 min (sim about 215-230 s) |
| `a2_s28148_off` | `seq_tour.py --seed 28148 --hold straddle --plan .../pilot_d10/seq_528148.json --stop-after 3 --a2-match off ...` | 15-25 min |
| `a2_s28148_ab` | the same with `--a2-match ab` | 15-25 min |
| `a2_s28153_off_regress` (optional) | s28153 with `--a2-match off`. Its trace must equal the PR2 record's bit for bit. This checks that the patch leaves the off path unchanged | 43-70 min |
| `a2_check` | `option_tests/a2_check.py` (no MuJoCo) | < 1 min |

**Pass/fail** (pre-stated in `OPTION_DESIGNS.md` §1.2 A2; coded in `a2_check.py`; unchanged by Revision 1). PASS
needs all four:
- **C1:** |mis_BA_z| at the end of H1 ≤ 0.4° at every B receive of the on runs.
- **C2:** s28153 k7 passes A2 on the first attempt at ≤ 55.95 mm.
- **C3:** s28148 k3 ≤ 55.90 mm.
- **C4:** the mean first-attempt straddle A2 aperture is 0.15-0.50 mm lower than the paired baselines. The baselines
  are the PR2 record for s28153 and `a2_s28148_off`; the comparison is pooled over both tours.

FAIL is any miss. Reported but not judged: s28153 t2 core rotation stays above 1.5°, the "A2 is not a cure-all" check.
If the regression job ran, a non-identical trace voids the result.

Revision 1 (2026-12-20): the values A2 is *predicted* to reach (k7 about 55.83 mm, minimum straddle margin +0.35 mm,
mean −0.26 mm; `OPTION_DESIGNS.md` S4) came from an additive width-misalignment model that the review (F5) found weak
across straddle rows, and k7's tail was the inherited cube-in-A offset (−1.60°), which A2 does not correct. Those
predicted values are `ASSUMPTION`. The pass lines C1-C4 stay as written; a FAIL at C2 (k7) would be consistent with the
revised picture, and X7 would test the cube-in-A part.

**Notes on the jobs:**
- I chose `ab` (the full A2 design) for the on runs. `b` (B roll only) would cost one more run per tour.
- PR2's seeds are development data only after a new decision row (`OPTION_DESIGNS.md` §1.2 A1 (c)). Running
  s28153 needs that row.
- D10's seeds already are development data (P-193 (b)).

## 3. A1: cage receive. NOT prepared as a patch, and why

The mechanism can be written as code, between H1 and H2 of `b_receive` and between R1 and R2 of `a_receive`:
1. The receiver closes to a cage.
2. The giver softens with `TU.set_grip`.
3. The receiver shifts along its pad normal and back.
4. The receiver closes fully, and the giver's force is restored.

It cannot yet be expressed **cleanly as a pre-stated test**, because three of its parameters have no basis yet:
1. **The giver's holding force.** In G3 the cube stood on a low-friction stand (`SQUARING_REPORT.md` §1), and
   `OPTION_DESIGNS.md` lists the mid-air case as an untested `ASSUMPTION`. No value exists that lets the cube rotate
   under one pad without sliding or dropping. A patch would fix a guess, and the pre-stated A1 prediction would then
   test that guess.
2. **The push distance.** G3's `shift` = 6 mm with `qcage` = 0.30 rad leaves a gap of about 2 mm per side (`FACT`:
   calibration 0.338 rad = 57 mm, 0.103 m/rad). On the stand, the 4 mm beyond flush translated the cube. In mid-air
   it would drag the cube through the giver's softened pads (`INFERENCE`). The distance must be re-derived; it cannot
   be copied from G3.
3. **The force-limit edit.** `TU.set_grip` changes `m.actuator_forcerange` during the run. D26 used it once, as fault
   F3. Using it twice per receive, 12-20 receives per tour, needs a decision on whether a per-receive gripper
   force-setpoint change is acceptable as a robot-side command (`ASSUMPTION` that it is; not decided).

What would come first, if A is chosen (`PROPOSAL`):
- a short development sweep in a new `experiments/D52_receive_squaring/cage_receive.py`, as `OPTION_DESIGNS.md`
  §1.2 A1 (b) describes: single handoff, `--start extended`, seeds 29881-29886, giver force × push distance
  (e.g. 10/20 N × 2.0/2.5/3.0 mm, c1 only, 6 runs per cell);
- its own pass rule: no unsupported step, no slide over 1 mm, and a residual about the pad-plane axes ≤ 0.3°;
- and only then the patch and the pre-stated 24-run test.

Effort and time: `OPTION_DESIGNS.md` gives 2-3 days. The sweep would add about 6 × 6 × 5 min ≈ 3 h of machine time
(`INFERENCE`).

## 4. E: replay Q3 = PR2 s28153 turn t2 (PREPARED, NOT RUN)

`replay_pr2_t2.py` is a new file. `replay_pr2.py` is unchanged.
- It replays exactly as `replay_pr2.py` does: D41 `replay.py` from the `2276c24` checkout, the same bit-identity,
  module, manifest and AuditedSim checks.
- Preset **Q3**: `{"tid": "s28153", "window_phase": "TA_t2", "stop_phase_end": "TURN_t2"}`.
- `FACT` (record): TA_t2 runs from 61.651 to 63.651 s, and TURN_t2 ends at 68.460 s. Sim time is 68.5 s; wall time is
  15-25 min (`INFERENCE`).
- One read-only audit addition: per-layer mean rotation about A's x and y. D41 keeps z only, and t2's re-seat was
  about A's pad normal (y).

**Pass/fail** (pre-stated in the script):
- V1/V2 as `analyse_replay.py`. A failure voids Q3.
- **P3a**, over the move:
  - |dl_y| < 0.3° and |dc_y| ≥ 1.5° → "core re-seat relative to A-held layer". E has a physical basis for t2.
  - |dl_y − dc_y| < 0.3° → "whole cube rotated in A's grip". E removes nothing; adopting E would hide a grip failure.
  - Otherwise "mixed".
  - `FACT`: in the record, res_A y went −1.350 → +0.708°.
- **P3b** (when the rotation happens) and **P3c** (E1 for t2 against 2.0°) are reported, not judged.

**Commands** (`run` must run inside the checkout; `analyse` runs in `experiments/D51_pr2_rca`):

```bash
# through the launcher (builds or verifies the plain 2276c24 checkout with third_party_cad):
bash option_tests/option_test.sh replay_Q3
bash option_tests/option_test.sh q3_analyse
# or directly:
cd ~/rubiknetic_optiontests/code_plain
OMP_NUM_THREADS=1 PYTHONPATH=$PWD/src /home/fwdev/.venvs/rubiknetic/bin/python -B -u \
  /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/replay_pr2_t2.py run --code $PWD
cd /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca
/home/fwdev/.venvs/rubiknetic/bin/python -B replay_pr2_t2.py analyse
```

## 5. The queue: optional entries, all disabled

`tools/after_pilot_queue.sh` gained an option that leaves its existing behaviour unchanged when it is not used:
- `--config FILE` adds config jobs, which run after the six built-in jobs.
- `--enable a,b` enables named config entries.
- `--only-config` runs only the config jobs.

Config jobs get the same gates, logs, `.ok`/`.failed` records and `pilot_r2` write check as the built-in jobs. Without
`--config` nothing changes: all 33 earlier tests pass, and 12 new tests cover the option (§7).

`tools/after_pilot_option_tests.conf` lists the seven entries, every one `0` (disabled). Examples:

```bash
Q=/mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh
C=/mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_option_tests.conf
bash $Q --config $C --only-config --enable a2_s28153_ab,a2_s28148_off,a2_s28148_ab,a2_check --dry-run
bash $Q --config $C --only-config --enable replay_Q3,q3_analyse
```

## 6. Findings that affect the already-prepared replays (FACT, checked 2026-12-19; fixed 2026-12-20, see below)

1. **WSL git cannot read the main repository's objects.**
   - `git archive 2276c24` from WSL (git 2.43) fails with "unable to read tree 83928750…". Windows git 2.55 reads it.
   - `INFERENCE`: `AFTER_PILOT_FAIL_PATH.md` step 5's `git -C /mnt/c/dev/Rubiknetic worktree add ... 2276c24`, run from
     WSL, will fail in the same way.
   - My launcher avoids this: Windows `git.exe archive` (read only), then a fresh WSL-git repository whose tree hash
     must equal `132804dc923ba2fef31d50b4fd1510566c3a5da6`. It was verified equal.
2. **`third_party_cad/` is git-ignored, so a fresh checkout or worktree has no robot model.**
   - `build_model.OUT_DIR` = `<checkout>/third_party_cad/robot/generated`. Other worktrees have it through a symlink to
     the main tree's copy.
   - `INFERENCE`: the replay checkout `/mnt/c/dev/Rubiknetic_wt_pr2_code` needs the same symlink, or every replay
     will fail at model load. `after_pilot_queue.sh`'s input check does not test for it.
   - My launcher links `/mnt/c/dev/Rubiknetic/third_party_cad` and checks that the model file is reachable.

**Fixed 2026-12-20** (commit "D51 after-pilot runbook and queue fixed ..."): `AFTER_PILOT_FAIL_PATH.md` step 5 now
makes the checkout with Windows git (`git -c core.autocrlf=false -C C:\dev\Rubiknetic worktree add --detach
C:\dev\Rubiknetic_wt_pr2_code 2276c24...`) and links the robot model from WSL; `after_pilot_queue.sh` refuses a
replay (or the X6/X4/C5 entries) if the checkout is missing or incomplete, was made by WSL git (a `/mnt/...` gitdir),
is not at detached `2276c24`, or has no readable `third_party_cad/robot/generated/xarm7_g2_1305+.xml`, and refuses the
GIF jobs without the model in the GIF worktree; `replay_pr2.py` refuses without the model. Tests with fakes in
`tools/test_after_pilot_queue.py`.

## 7. What ran (all offline; no MuJoCo)

All of these ran on 2026-12-19, in WSL, one Python process at a time, each after a check that ≥ 5 GB was free (7 GB
was available each time). Peak RSS was at most 123 MB.

| What | Where | Result |
|---|---|---|
| `a3_coverage.py` (A3 offline, §1) | this worktree | exit 0, 1512 s |
| `experiments/D52_receive_squaring/test_a2_match.py` | this worktree | 38 passed, exit 0 |
| `tests/test_d28_seq_tour_static.py` (patched) + `test_a2_match.py` | throwaway checkout `~/rubiknetic_optiontests/code_a2` (tree of `2276c24` + patch) | 53 passed, exit 0 |
| `test_replay_pr2_t2.py` | this worktree | 4 passed, exit 0 |
| `option_tests/test_a2_check.py` | this worktree | 5 passed, exit 0 |
| `tools/test_after_pilot_queue.py` | this worktree | 45 passed (33 earlier + 12 new), exit 0 |
| `git apply --check` of the A2 patch | WSL-git throwaway checkout | OK |
| `option_test.sh --prepare a2` (builds the checkout; no Python) | `~/rubiknetic_optiontests/code_a2` | exit 0; tree hash verified |

Patch sha256 `65d0d13c8f082eb63980c0f270086c5eaec97d015b52ebb871b2af519a483b66`. The launcher records it in the
checkout's `MANIFEST.txt` and rebuilds the checkout when the patch or the D52 files change.

**Defects these offline tests caught and fixed before any run** (`FACT`):
1. **The first patch could not even be imported.** `main()` used `A2_MATCH` as an argparse default before its
   `global` statement, which is a SyntaxError.
   - The patched static test's subprocess imports caught it.
   - Fixed with a literal default `"off"` and regenerated. The patched static test then passed.
2. **`a2_match.rotvec` returned about 0 for an exact half turn.** As a result, `nearest_axis_rotation`, which chose
   by |rotvec|, could take a candidate 180° away for an exactly single-axis mismatch.
   - Fixed: choose by largest trace, and use an exact axis near π. A new test covers it.
   - D51's `closure_pose.residual` (an analysis file; **not edited**) has the same construction. `a2_check.py` now
     computes the same quantity with the fixed helper.
   - A random check of 12 000 rotations, with one component as small as 1e-12 relative, found 0.0° difference
     between the two (`FACT`). The flaw needs two components exactly zero, so the D51 results from simulated records
     are unaffected (`INFERENCE`).

**Not run:** any MuJoCo simulation, replay, compile or rendering. In particular none of `a2_s28153_ab`,
`a2_s28148_off`, `a2_s28148_ab`, `a2_s28153_off_regress`, `replay_Q3`, or `a3_compile.py`. `a2_check` and
`q3_analyse` have no inputs yet.

## 8. Review checks X6, X4 and the cause-5 test C5 (PREPARED 2026-12-20, NOT RUN; X4 and C5 are diagnostic state edits)

Added after merging the independent review (`0f71be6`) and its revision. One new script, `x_t18_variants.py`, with
unit tests `test_x_t18_variants.py` (28 tests, no MuJoCo). Its docstring holds the pre-stated outcomes; they are copied
from the review's table (section 3) for X6 and X4, and stated here for C5.

How (`INFERENCE` from D41 `replay.py`): replay_pr2.py's replay from the Windows-git checkout of `2276c24`; before the
first step of the turn's TA phase the process forks once per variant (the controller state, RNGs included, is
inherited), each child applies its edit and runs to the end of the turn, the parent waits, then continues unedited as
the control and is compared bit for bit with the record over the whole window.

| Check | Trial, turn | Edit | Pre-stated outcome |
|---|---|---|---|
| X6 | s28151 t18 | core position +1e-9 m along world x, y, z (3 runs) | spread of t18 core rotation < 0.1° "stable"; > 0.3° "Hns: unstable" (the 2.19° is not a stable mechanistic quantity); otherwise "between" |
| X4 | s28151 t18 | core squared in A's grip (rigid rotation about the cube centre; angular velocity kept in world axes) | ≤ 0.5° "H1 (cause 1)"; 1.2-1.4° with \|w_y\|/\|w\| ≥ 0.7 "Hmc (cause 5), about A's pad normal"; otherwise "neither as stated" |
| C5 | s28154 t4 (−y half turn, \|r0\| 0.48°, 1.481°) | as X4 | ≥ 1.0° "cause 5"; ≤ 0.5° "cause 1"; otherwise "mixed" |

Validity, all pre-stated: V1p (prefix bit-identical, no module differs), V1c (control bit-identical over the window
and equal to the record's core rotation), Vm (move()'s own core_rot_deg captured; the audit-based value agrees to
0.05°); for X4 and C5 also E1 (residual after the edit ≤ 0.01°), E2 (no cubie-robot penetration > 0.5 mm right after
the edit; otherwise VOID), E3 (residual at the end of TA ≤ 0.5° for X4, ≤ 0.2° for C5; otherwise UNDECIDABLE).

**Disclosure rule.** X4 and C5 set the cube's state by hand, and X6 perturbs it by 1e-9 m. They are counterfactual
diagnostics outside every evaluation (CLAUDE.md: no free state edits during evaluation). The script refuses to be
imported (except by its tests), writes only under `out/X6/`, `out/X4/`, `out/C5/`, appends the disclosure to the
AuditedSim violation list of the edited run (so every record of that run shows it) and marks every output
`DIAGNOSTIC_STATE_EDIT`. A test checks that no file under `src/`, `experiments/E9_scored_g4/` or `tests/` names it.

Queue entries (all disabled) in `tools/after_pilot_option_tests.conf`: `x6_t18_perturb`, `x6_analyse`,
`x4_t18_squared`, `x4_analyse`, `c5_s28154_squared`, `c5_analyse`, and `x7_q2_squared` (a placeholder that refuses:
X7 is not prepared). `after_pilot_queue.sh --review-order` runs Q1, Q2, then the enabled X6, X4, C5, X7 entries, then
Q2c, Q1c and the GIF jobs. X5 is not prepared.

Machine time (`INFERENCE`, 12-18 s wall per simulated second): X6 and X4 each about 1.8-2.7 h for the prefix to
530.8 s plus a few minutes per variant; C5 about 27-40 min for the prefix to 124.5 s. Memory: while a child runs, the
waiting parent stays resident (copy-on-write), about twice one replay's RSS.

## 9. Q4 and C5b: s28157 turn t8, the third PR2 core-rotation excess (PREPARED 2026-12-20 after PR2 ended, NOT RUN; C5b is a diagnostic state edit)

Written after `PILOT_DONE`, with the records of tours 7-10 read; before either test ran. Context and the post hoc
fit the C5b readings use: `docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md` §2 and §8.

| Check | Trial, window | Edit | Pre-stated outcome |
|---|---|---|---|
| Q4 | s28157, TA_t8 start (255.729 s) to the end of TURN_t8 (263.538 s); `replay_pr2.py --preset Q4` (named Q4: Q3 is the s28153 t2 replay of §4) | none | V1, V2 as Q1 (void if either fails); P4a: ≥ 50 % of the core's rotation about A's pad normal (y) during B's roll → "drag", otherwise "grasp/release induced" (prediction "drag", weak); P4b reported only (the audit has per-layer yaw about A's z only; t8 rotates about y) |
| C5b | s28157 t8, forked before TA_t8 | as X4 (core squared in A's grip) | ≤ 0.3° "cause 1"; ≥ 1.0° "move type"; 0.3-1.0° with w_y < 0 and \|w_y\|/\|w\| ≥ 0.7 "cause 1 + half-turn push"; otherwise "mixed" (prediction "cause 1 + half-turn push") |

Validity of C5b: V1p, V1c (record 2.262743°), Vm, E1, E2 as X4; E3 ≤ 0.2° as C5. Disclosure as §8: outputs under
`out/C5b/` only, every output marked `DIAGNOSTIC_STATE_EDIT`.

Queue entries (all disabled) in `tools/after_pilot_option_tests.conf`: `replay_Q4`, `q4_analyse`,
`c5b_s28157_squared`, `c5b_analyse`; `replay_Q4` and `c5b_s28157_squared` get the same checkout checks as the
built-in replays. `--review-order` places them after C5 and before X7. Example (WSL, only after step 5's checkout
exists; nothing else may run):

```
bash /mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh --config /mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_option_tests.conf --only-config --enable replay_Q4,q4_analyse,c5b_s28157_squared,c5b_analyse
```

Machine time (`INFERENCE`, 12-18 s wall per simulated second; Q2 and Q1c estimates in README §7 use about 12-13):
Q4 about 53-79 min (263.5 s simulated); C5b about 51-77 min for the prefix to 255.7 s plus a few minutes.
