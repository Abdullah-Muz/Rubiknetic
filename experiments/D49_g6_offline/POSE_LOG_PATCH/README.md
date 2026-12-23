# N2: how the poses of all cube pieces can be saved (design, comparison, unapplied patch)

> **State since draft v3.1 (2026-12-22): applied on branch `g6-offline-tools` and extended.** This note and the patch file describe the first version.
> Changes after the closure review: (1) the reproducibility re-run keeps the log **on**; the test whether the log changes the tour is a separate run
> with the log off (item 3 under "To do" is withdrawn). (2) A missing or incomplete log makes the solve count as not solved; both scorers apply this. (3) Also
> saved: a fingerprint of the whole simulated state, the core's name and the joint addresses, so that the state is recomputed a second time from `qpos`. (4) The
> number of comparisons with the trace is reported and must be above zero. (5) **The sentence that G4 "needs no decision before the freeze" is wrong:** the
> user must accept G4's stored labels, or change `run.py`, before that freeze (v3.1 §2, V3-12). Frozen-path statement checked against G4's list only.

2026-12-22. UNSCORED; PROPOSAL; NOT IN FORCE. Answers finding N2 of `../REVIEW_DRAFT_v2_INDEPENDENT.md`. No simulation, compile,
render or replay was made. Frozen files were read, not changed. `run.py` below is `experiments/E9_scored_g4/run.py`.

## Answer

1. **Save the poses in G6 only, from outside the executor. Leave G4 as it is.** The G6 adapter wraps the one method with which the
   executor already reads the cube, and copies the raw poses at each reading.
2. **The G4 freeze does not have to wait for this, and nothing has to be added to it.** The patch changes no G4 frozen path. It can be
   applied before or after the freeze.
3. The patch is `0001_piece_pose_log.patch`, not applied. Its 20 tests pass without MuJoCo.
4. One thing is still an `ASSUMPTION`: that a real tour with the log is bit for bit the same as one without. It needs one real tour that
   the plan contains anyway.

## The gap (`FACT`, code on `main` `49cac47f`)

- The executor reads the cube only through `CubeReadout.observe` (`src/rubiknetic/cube_physics/readout.py`): once when the arm is built,
  at t0 (`seq_tour.py:442`), before each turn (`:1017`), after each turn and again after the roll-back (`two_arm.py`, `move`), and at
  the end (`:1198`).
- Only the labels are kept: `t0_observed_state`, `observed_state` per turn, `final_observed_state`. The readings themselves are thrown
  away. The trace holds the core position, `phase_end_core_pose` the core pose. No file holds the other pieces.
- So the review is right that the state cannot be recomputed. One detail differs: there are 3 readings per turn plus 3, not one. All go
  through the same code, so a fault in that code would still go unseen.

## Four ways compared

| | A. Wrapper outside the executor | B. New field in the runner or the freeze series | C. Replay after the run | D. G4 unchanged, G6 only |
|---|---|---|---|---|
| Files | new `src/rubiknetic/g6/pose_log.py`, `g6_pose_rescore.py`, one test file; small edits in `seq_tour_adapter.py`, `real_start.py`, `g6_integrity.py` | the runner never sees the cube, so `seq_tour.py`, `readout.py` or a hook inside `run.py` must change | one new script like `experiments/D41_rca_replay/replay.py` | the same files as A |
| Any of them in `FROZEN_PATHS`? | **no** | **yes**, all three | no | **no** |
| Effect on PR3 | none | `seq_tour.py` and `readout.py` are on the 41-entry controller list: PR3 would no longer count as the pilot (P-210 (2)). `run.py` is not on that list, but after a PR3 pass only scoring, report and documentation changes are allowed, so it needs a user ruling | none | none |
| Can the physics change? | no by construction: it copies fields after the reading and returns the reading unchanged. To be confirmed once by a bitwise comparison | same, but in frozen code | no: it is a second run | as A |
| Storage per tour (`INFERENCE`) | about 3.6 kB per reading: 0.08 MB for six turns, 0.12 MB for stage S, 0.23 MB for stage R, against about 30, 46 and 90 MB of arrays today | same | same, plus the replay's own arrays | as A |
| Extra machine time | none | none | the whole tour again: 2.3 h for a G4 tour in PR2; 3.3 h (stage S) or 6.4 h (stage R) at quiet speed | none |
| What the re-scorer uses | the poses of the run itself | the poses of the run itself | poses of the replay; valid only if trace and signals match bit for bit over the full length | as A |
| Weak point | wraps a method at run time; must be disclosed | cost for G4 | matching has been shown for the first 18 s of a tour (D41 smoke: 2,220 trace rows and 24,423 signal values, with far heavier hooks) and for prefixes up to handoff 5, never for a full tour | the G4 scored records keep the gap |

**Recommendation: D, done by A.** Reasons:

- A gives the data of the run itself at no cost in machine time and no contact with a frozen file.
- B would risk the pilot that is running, for a field that G4's own gate text does not ask for.
- C is too expensive as the normal way. It stays available for G4: any scored G4 tour can be replayed later with the recorder on. This
  needs no decision before the freeze. Until then the G4 report should say that its cube states are stored labels.

**Precedent for wrapping (`FACT`):** `experiments/D28_g4_planner/indep_check.py` replaces `CubeReadout.poses` with wrong values to test
that the controller does not use it. D41 wrapped `ctrl_step` and compared bit for bit.

## What the patch does

- **Saves at every reading:** time, core position and rotation, position and rotation of the 26 pieces in world coordinates, the full
  `qpos` vector, and once the 26 body names and the pitch. Nothing is rounded or moved to the nearest state.
- **Where:** inside the tour's existing trace file, under names that start with `cubepose_`. A separate file would be a "foreign file"
  for the frozen G4 file checks. The record hash, the ledger and the bitwise re-run then cover the poses without a change.
- **If copying fails:** the tour goes on unchanged, the error is stored, and the re-scorer refuses the log.
- **Off by default** in the adapter, so old tests with fake executors keep their behaviour. The real start path switches it on.
- **`qpos` is saved** so that pictures of the cube at the start and the end can be made later with a second model (see
  `../N1_ROUTES_TO_A_G6_PASS.md`).

## How the state is recomputed (`g6_pose_rescore.py`)

1. Standard library and numpy only; no project code.
2. The home cell of each piece comes from its body name. Position and rotation are put into the core frame and compared with the 24
   cube rotations, with the oracle's tolerances (0.15 pitch, 15°).
3. Each of the 54 stickers is carried to the face it points to now. Corners and edges are read from the stickers. The project's oracle
   works with integer cells and orientation rules instead.
4. Every label of the record is compared: t0, before, after and after the roll-back of every turn, and the end. A change between two
   turns is reported. The core position must match the trace, so a log from another tour is found.
5. Result per tour: AGREES, DIFFERS, NOT_CHECKABLE, ABSENT or NO_TOUR (void or crashed tour, a failure anyway). An incomplete log never reads as AGREES.

**It does not find:** a record and a pose log rewritten together, or an error in the simulator's own poses.

## Tests (`FACT`, 2026-12-22, WSL, MuJoCo blocked, one process, 53 MB)

`test_d49_pose_log.py`: **20 passed** in 5.9 s, run in a scratch copy with the patch applied. The first run had 1 failure: my test expected a
layer turned by 10° to be readable. The project's oracle refuses it as well (a corner is then 0.25 pitch off). The test now compares both
implementations over 13 angles.

Covered: 120 random states against the cube model; record and old arrays unchanged with the log on; a wrong end label found; a hidden
turn found; five kinds of incomplete log refused; recorder errors do not reach the tour; the method is always restored; the frozen
source still reads the cube at the seven expected places.

**Not run:** the existing D49 and D53 suites with the patch applied. Run `test_d53_executor.py`, `test_d49_d53_findings.py` and
`test_d49_docs_consistency.py` when it is applied.

## To do when it is applied

1. Decision-log row (draft v3, V3-2), then `git apply POSE_LOG_PATCH/0001_piece_pose_log.patch`.
2. Wire the result into the combined verdict. Proposed: a tour that is not AGREES gives RERUN_REQUIRED, as every other disagreement
   between the scorers; after a check of the cause the user decides. Not in the patch, because the consequence is a decision.
3. First real use, S1 part 2: re-run one solve with the log **off** and compare `tr` and all signal arrays bit for bit. This tests
   repeatability and the recorder in one run. If they differ, one more re-run with the log on tells the two causes apart.

SHA-256 of the patch (LF line ends): `9b10b4726c79a4dee7ccce43c6db0697aa0bfa6b2f088ac3840d1a907b8e4473`.
