# Closure review: G6 draft v3 and the answers to N1-N11 (UNSCORED; REVIEW DRAFT)

Same reviewer as `REVIEW_DRAFT_v2_INDEPENDENT.md`. 2026-12-22. Reviewed: `9318b204..dc678796`. By reading and arithmetic only: no
simulation, compile, replay, render or test run, and the patch was not applied. Nothing under `pilot_r3/run` or `pilot_r3/logs` was read.
"v3" = `PHASE_6_G6_PREREGISTRATION_DRAFT_v3.md`, "N1 note" = `N1_ROUTES_TO_A_G6_PASS.md`, "patch" = `POSE_LOG_PATCH/0001_piece_pose_log.patch`.
Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## Verdict: WITH CHANGES. Nine findings closed, two partly closed, seven new defects

v3 is a clear improvement and its numbers are right. Before it is used: fix D1 (the planned re-run without the pose log voids its own
run) and D2 (route 1 contradicts rules kept from v2). On the pose log the author is right for G6. For G4 one short decision is still needed before
the freeze (§2).

## 1. N1 to N11

"Closed" means closed in the text. Most rules still need code (v3 §10) and the user's decisions (v3 §9).

| Id | Status | Evidence |
|---|---|---|
| N1 | **PARTLY** | A route now exists and v3:66-90 says what each result allows. My own proposal was wrong: `trials.py:80` switches the stickers off in the tours. Route 1 still has the gaps of §3 |
| N2 | **PARTLY** | The design is sound (§2), but it is not applied or wired into the verdict, and its first test is broken (D1) |
| N3 | CLOSED | v3 §6.3 proposes a row like P-218. It waits for V3-3. See D6 |
| N4 | CLOSED | Both stops are in v3:153-158; the table recomputes. Side effect: D4 |
| N5 | CLOSED | v3 §7 has 0/846, the 14 / 38 % chance that G6 starts, D10 by hold, and the turn margins |
| N6 | CLOSED | Caps of 62 h and 367 h recompute (61.8 and 367.4), and passes over started trials are reported |
| N7 | CLOSED | v3 §5.2 corrects v2 §7.3, adds k₁, and limits item 4 to first attempts |
| N8 | CLOSED | v3 §2 covers INCOMPLETE, INVALID, a failed scored run, and a crash with resume |
| N9 | CLOSED | One total table and compile caps; all recomputed (§4) |
| N10 | CLOSED | S2 dropped, two long plans added; which draws they use is not stated (D7) |
| N11 | CLOSED | Every item listed in v3 §8. The text in `recolour.py:66` and the guard in `s1_compile.sh:64` are still unchanged |

## 2. "Nothing about piece poses must be settled before the G4 freeze"

I tried to refute this in four ways.

**(a) Frozen paths. Holds for G2 and G4.** `FACT`: the patch touches six files: three in `experiments/D49_g6_offline/`, one in
`experiments/D53_g6_s1_tools/`, two in `src/rubiknetic/g6/`. G4's list has 82 entries, identical on `main` and `g4-freeze-r3`. The freeze series
makes it 85 by adding `check_plans.py`, `make_trials.py` and `test_g4_check_plans.py`. Neither list, nor G2's, contains any of the six files or a folder
above them. No patch of the series edits them either.
*One exception in wording:* the old M1 list (`cube_physics/scored.py:49`), which the G1 runners M4 to M7 also use, freezes the whole of `src`. It is only a check for
**uncommitted** files when a G1 run starts, and `src/rubiknetic/g6` already exists there. No practical effect, but the author tested `run.py`'s list only.

**(b) Does copying change what the executor sees? No, by code reading.** `FACT`: the original method runs first and its result is returned as is.
The copy reads `mjData` fields into new arrays, calls no MuJoCo function, draws no random number, and catches its own errors.
`observe` itself is documented as writing nothing. A bitwise run is still needed as proof.

**(c) Is the re-scorer independent of the reading code? Mostly.**
- Independent: it imports only the standard library and numpy, takes each piece's identity from its body name, and derives the state by a different method.
- Shared: the recorder takes the core id, the piece ids and the pitch from the same `CubeReadout` object; it reads at the same moments; it uses the same MuJoCo
  pose fields. A reading taken at the wrong time, or stale poses, would fool both. `qpos` is saved but never used as a cross-check.
- The check that the log belongs to the tour (core position against the trace, patch line 208) is skipped silently if the trace has another width or no
  row within 5 ms, and the result does not say how many readings were compared.
- `PROPOSAL`: report that number and require it to be above zero; save the core's name.

**(d) G4's own scored tours: the gap stays, and the choice closes at the freeze.** `FACT`: G4 loads the executor through `SeqTourExecutor` inside `run.py`, a frozen
file, so this wrapper cannot reach the scored tours. G4's verdict takes the state from the stored `observed_state` labels.
- *Does the gate text need more?* **No, in my reading.** G4 asks for verified continuity and "reproducible state traces". The labels come from an oracle the controller
  does not use, the logic is recomputed from them, and G4 has a bitwise re-run. G2 was signed off on the same kind of evidence.
- *But* the general standard asks for "independently checked physical/logical state", and the G4 text says that its criteria use "raw record values"
  (`PREREG_REV3_CANDIDATE.md:1240`). For the cube state these are labels. I found no G4 text in `experiments/E9_scored_g4` that says so.

**Conclusion.** The author is right that **G6** does not hold up the freeze. The note is wrong that G4 "needs no decision before the freeze" (`POSE_LOG_PATCH/README.md:43-44`).
**The user must decide before the G4 freeze**, because the text and `run.py` are fixed there:
1. *Recommended:* accept the labels and add one limitation sentence to G4 §12 in the freeze commit. No code, no effect on PR3.
2. Or add the recorder to `run.py`. It is not a controller path, but after a PR3 pass only scoring, report and documentation changes are allowed, so it needs a
   ruling and a review.

A later replay of single tours stays possible in both cases, if it matches bit for bit.

## 3. N1: is route 1 enough for the gate?

**In principle yes, as now described no.** Painted stickers, a plan made only from a camera reading, runs after G5, and the piece poses cover items 1 to 5 and the pass
line, if the user accepts a painted start as a legal scramble. Three things break it as written:

1. **Two processes can hide a reset** (N1 note:56-58). Process 1 reads the cube; process 2 builds a new scene and runs the tour. If the reading needs the
   second view, the arm moves and turns the cube in process 1, and process 2 then starts as if that had never happened. That is a reset between observing
   and acting, which the gate forbids. The bitwise comparison of start poses would not notice. `PROPOSAL`: either all views come from fixed cameras before
   anything moves, or reading and tour share one simulation.
2. **The true state still decides which trials run.** `FACT`: the trial list carries `scramble` and `solution`, and `g6_runner.py:214` and `:250` refuse a
   start unless the plan solves the **true** X. After a misreading the runner would refuse the trial instead of recording a failed solve.
3. **The redraw rule leaks too** (D2).

**Other ways the true state could leak:**
- the draw seed, from which X follows; the reading and planning processes must not get it;
- the painted model: `rgba` values and piece names hold X exactly. Only images may leave the rendering process;
- the true cube or camera pose given to the reader instead of the robot's own belief;
- the solver falling back to the registered solution, or a person repeating a reading that failed;
- error texts and file names that carry the scramble.

`PROPOSAL`: a test in which X in the trial list is deliberately wrong: the readings, the plan and the tour must not change; only the verdict may.

`INFERENCE`: route 1 observes the cube at the start only. That fits "observes, plans and executes", but the claim should say it.

## 4. Stops, caps and time, recomputed

Same model as before: independent operations, 150 operations in S1, stages S and R of 10 and 30 solves.

| True rate | S1 line passed | S3b passed (1 of 3 long) | Stage S has a pass | **Reaches stage R** | Also passes the 10-failure stop | Without S3b |
|---|---|---|---|---|---|---|
| 0.35 % | 100 % | 97 % | 100 % | 97 % | 97 % | 100 % |
| **1 % (good)** | 100 % | 75 % | 100 % | **75 %** | **74 %** | 99 % |
| 1.51 % (PR2) | 99 % | 53 % | 100 % | 52 % | 48 % | 91 % |
| 2.10 % | 96 % | 32 % | 99 % | 31 % | 22 % | 69 % |
| **4 % (poor)** | 61 % | 5 % | 75 % | **2.4 %** | **0.4 %** | 7.5 % |

- The poor robot is stopped well. Under v2's rules it reached stage R 45 % of the time.
- The good robot is stopped **one time in four**, almost only by S3b (D4). It would pass about 11 of 30 long solves.
- **Machine time confirmed** (`FACT`, arithmetic): 265-284 h = 11.0-11.8 days quiet; 15.1-16.2 days at PR2's speed; 503-540 h = 21.0-22.5 days at 1.9 times slower.
  Compile 30.9-43.7 CPU-h also agrees. A failure of the first 10 long solves saves 129 h or 245 h.

## 5. New defects in v3

| Id | Severity | Defect | Fix (`PROPOSAL`) |
|---|---|---|---|
| **D1** | **High** | v3:128-129 makes the one S1 re-run **without** the pose log. `g6_rerun.py` compares every array, so the nine missing `cubepose_*` arrays make it NOT_REPRODUCED and the run INVALID (P-202); the S1 plan then stops (S-4). There is also no switch: `real_start.py` fixes `pose_log=True`, and editing it changes a pinned code hash | Keep the re-run identical, with the log on. Test the recorder in one extra, separately declared run compared on `tr`, `phases` and the signals only (about 3 to 6 h) |
| **D2** | **High** for route 1 | v3:117 keeps v2 §3.3: all plans compiled before the freeze, and a draw that cannot be planned or compiled is replaced outside N. Under route 1 the plan follows from the reading, so a misreading that cannot be planned would drop out of N | Under route 1 no redraw after a reading: an unreadable, unsolvable or uncompilable start is a failed solve |
| D3 | Medium | v3:84 ticks item 5 when stage R stops after 10 of 30. Twenty registered scrambles were then never evaluated | Leave item 5 open, or let the user decide; always show "10 run, 20 not run" |
| D4 | Medium | S3b stops a good robot (1 %) 25 % of the time. "Otherwise the user decides" is then a decision taken after seeing results | State the 25 % beside the 47 %, and fix the fallback in advance: for example up to 5 attempts (10 %), or stage S only |
| D5 | Medium | A pose log that is only incomplete (one recorder error) also gives RERUN_REQUIRED (v3:127). The record exists, so the trial never runs again and the run can never become final | Decide in V3-2: DIFFERS gives RERUN_REQUIRED; NOT_CHECKABLE or ABSENT is a failed solve |
| D6 | Medium | Memory is checked only before a solve (v3 §6.3). A long solve lasts 6 to 12 h, and the other program can grow meanwhile. The coordinator reports that a memory crash has just killed the pilot | Add a rule before S1: a larger reserve than 2 GB, taken from that crash, and a stop after a set number of memory kills |
| D7 | Low | S1 part 2 plus three long solves take 61.5 h at 1.9 times slower, above their 60 h cap; block P has no cap; the two long compile plans have no draws or seeds named | Cap 65 h; add a cap for P; name the draws |

## 6. Decisions for the user

1. **Before the G4 freeze:** accept G4's stored state labels with one limitation sentence, or add the recorder to `run.py` (§2 d).
2. V3-1: route 1, with the three repairs of §3.
3. V3-2: what an incomplete pose log means (D5).
4. V3-4: the S3b rule, knowing it stops a good robot one time in four (D4).

## 7. Not checked

PR3; the 29 tests the author reports; the old suites with the patch applied; whether a tour with the recorder is bit-identical; whether
the visual model has the same `qpos` layout; the G5 reader.
