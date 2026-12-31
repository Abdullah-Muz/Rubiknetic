# G6: how the camera route changes the runner

2026-12-24. **The part that does not need G5 is built (`1b899405` and later); section 6 says where this design was wrong. The part that needs G5 is still design only.** NOT IN FORCE. Points A, B and D of `G6_OPEN_CHOICES_LISTS_2026-12-24.md`. Everything is a `PROPOSAL` unless marked. G5 files were read on `g5-plan-from-camera` (`491d7e07`) and
`g5-perception-kickoff` (`325ba557`); `src/rubiknetic/perception/` is the same on both, the folder `D59_g5_closed_loop` exists only on the first.

## 1. The change

1. **A list without plans (A).** With `start_source: "camera"` the runner accepts solves whose five fields `AFTER_READING` are null, with no compile summaries and no plan hashes. Time estimates come from `g6_camera_start.PLANNING_COUNTS`.
   A paper list stays exactly as today. An unknown value of `start_source` is refused.
2. **The start record (A).** For each solve the runner writes one folder `starts/TID/`, each file once: request, reading, planning result, compiled plan, and `START.json` with
   `ticket, view hashes, calibration_sha256, reading_sha256, plan_result_sha256, plan_sha256, compile record (command, exit code, seconds, code hash), state hash / steps / time before the pictures and when the arms move on, outcome, reason`.
   Its hash goes into the attempt registry before the arms follow the plan. So no reading can be exchanged later.
3. **Binding.** For camera lists the record's solution and plan are compared with `START.json`, not with the list. Both scorers work out the chain again: reading, chosen state, solution, turns of the plan, turns of the tour. The scramble X
   is still compared with the list, only in the verdict.
4. **A start that fails** (`start_outcome` = FAILED) gives a record with its reason and no turns: a failed solve in N, and one failure in the go rule.
5. **The route inside the pinned SHA-256 (B).** `start_source` is added to the hashed fields when present, as `block` is today. Lists without it keep their SHA-256.
6. **"After G5" at the start (D).** `freeze_start_problems` asks for the G5 sign-off (exact words: open choices, section 4) for every registered camera list. The function `signed_off` moves from the builder into pinned code; the builder then imports it.

## 2. Pinned files touched

| File | Change | Lines, about | Before G5? |
|---|---|---|---|
| `g6_integrity.py` | route in the SHA-256; binding to `START.json`; start folder complete and unchanged | 90 | yes |
| `g6_exec.py` | accept null plans; start step before the tour; plan hash from `START.json`; G5 question | 90 | yes, with a made-up executor |
| `g6_camera_start.py` | format of `START.json`; writing and checking it | 110 | yes |
| `g6_rescore.py`, `g6_verdict.py` | solution and plan from the start record; the chain, written twice, no shared code | 60 + 50 | yes |
| `g6_rerun.py` | the repeat reads and plans again; compares reading and plan | 40 | yes |
| `g6_go.py` | `signed_off`; solution and plan hash of a camera preparation solve; `PLANNED` stays False until all is shown | 40 | yes |
| `src/rubiknetic/g6/seq_tour_adapter.py` | hand the pause, the pictures and the second plan to G5's executor | 100 to 200 | **no** |
| new: the start process (guarded; reader, solver, planner, compiler) | G6's own copy of the wiring | 200 | half: without pictures and compiler |

**Size (`INFERENCE`):** about 700 lines of code and 45 tests (about 700 lines) before G5; 200 to 300 lines and about 10 tests after. My writing takes minutes; the test runs set the pace (one file at a time, about 10 minutes for the files touched, several
rounds). I expect one to two hours before G5, and a review after it. After G5 the machine checks come on top: at least one short solve with cameras and its repeat, 7 h at quiet speed, 13 h on a slow machine.

## 3. What must come from G5

| Needed | File and fields | State |
|---|---|---|
| logged reading | `D59/reading_log.py`, schema `d59-g5-logged-reading-v3`: `schema, id, grasp, view1, view2, fused`; a view: `label, reason, state, confident, source, cameras, facelet_samples`; `parse`, `choose` | exists; its review left two high findings open (E5, E7) |
| reading in G6's cube format | `perception/g6_adapter.py`: `from_reading`, `record_fields` = `schema, camera_status, camera_reason, camera_source, camera_observed_state, camera_facelets_g6` | exists on both branches |
| plan from a reading | `D59/camera_planner.py`, schema `d59-g5-camera-plan-v2`: `schema, reading_id, reading_sha256, action, reason, used, read_state, solver, plan, compiled`; plan: `start_grasp, already_done, cost, steps, unrun_edges, turns, edge_set` | exists, but stops above 6 turns (`MAX_CAP = 6`). **For G6 there is D61** (`g6_wrapper.py`, up to 20 turns, with the solver of this branch), reviewed, not merged |
| guarded process | `D59/plan_worker.py --readings DIR --out DIR` | exists; its list of allowed files must include G6's solver tables |
| saved pictures | `D59/frame_store.py`: entries `scene`, `frame` (`k, view, camera, kind, sim_time, exposure, clean_sha256, seen_sha256`, ...), `none` | exists; never used with real pictures |
| compiler for such a plan | `D59/planner_adapter.py`, `Compiler.compile(plan_result)` | only a declaration there. **On this side written and switched off:** `g6_compile.compile_from_reading` (section 7) |
| plan from the grasp after the second view | needs changes in two G4-frozen files (W-14) | **does not exist**; after the G4 sign-off |
| pause, pictures, second plan in one simulation | new revision of `seq_tour.py` (W-6); proof that it behaves as in G4 (W-15) | **does not exist**; after the G4 sign-off. No field names yet |
| pictures of the painted cube | `src/rubiknetic/g5_scoring/real_executor.py` | written, never run, switched off |

## 4. Tests needed

- A camera list with null plans starts; a paper list with a null plan is refused as today; the old SHA-256 values do not change; changing only the route changes the SHA-256; a misspelled route is refused.
- `START.json` missing, changed, exchanged between two solves, or written after the first turn: INVALID. Reading, plan or solution changed alone: INVALID in both scorers.
- A wrong X in the list changes the verdict only: request, reading, plan and tour stay the same bytes. Nothing in the request gives X away (`leaks`).
- Each of the seven failed starts gives one failed solve, is never repeated, and is counted by the go rule and by the stop of stage R.
- A registered camera list without the G5 row, or with a withdrawn one, is refused before the list is used up.
- One walk through all commands with a camera list, a made-up executor and made-up readings.

## 5. Open questions (not decided here)

(As built: 1. the same state must be read again, pictures may differ; 2. reading and plan are compared, picture differences are only reported. Both still to be confirmed.)

1. **After a crash from outside** the solve begins again and reads again. Recommended: the second reading must equal the first, byte for byte; otherwise the solve has failed. Both are kept.
2. **The repeat run:** must pictures be equal bit for bit? `ASSUMPTION`: rendering repeats exactly on the same machine; never tested. Recommended: reading and plan must be equal; different picture hashes are reported.
3. **Building the first part now** changes seven pinned files. No preparation solve exists yet, so nothing is lost. The last part changes pinned code again, so `PLANNED` keeps the preparation solves waiting for it.

## 6. As built, and where the design was wrong

**Files:** `g6_camera_run.py` (start, files, order, first check), `g6_camera_g5.py` (the six parts that are still owed; each refuses), second check in `g6_rescore.py`, tests in `test_d49_camera_run.py`, stand-ins for tests in `g6_camera_standin.py`.

| The design said | Why it was wrong | Built |
|---|---|---|
| the runner makes the start step before the tour, in `g6_exec.py` | reading and tour are one simulation (draft §3.3), so no plan can exist when the tour begins | the tour calls the runner's start step from inside its pause |
| the start's hash goes into the attempt registry, without saying who writes it | the tour runs in a worker process while the runner also writes the registry; two writers would break its chain | the worker asks by a file, the runner logs the hash and answers; the arms wait. The reading is logged on its own, before anything is planned |
| folder `starts/TID/` inside the run folder | the frozen G4 file check makes every unknown folder INVALID | a folder `RUN_camera` beside the run folder, one subfolder for each attempt |
| the leak search covers every text | five digits of a seed can stand in a SHA-256 by chance, and a good solve would fail | full hashes are not searched |
| the G5 question is asked in `freeze_start_problems` | that function has no committed decision log | asked in `real_start.py`, where the approval is checked; `signed_off` moved to the pinned `d53_common.py` |
| **the solver uses "the rule of each stage"** | for short solves that rule contains the length of the scramble (ten turns). A robot that only sees the cube cannot know it | not built. Goes ahead under P-214 (not an answer of the user): one rule from the reading alone, limited by search steps, never by seconds; `G6_OPEN_CHOICES_LISTS_2026-12-24.md`, section 6, K |
| the file guard was only named in the text | no program asked for it: with the five parts of G5 a start would have gone through, and a reader inside the tour's process could take the scramble from the run folder (review H1) | the guarded separate process is a part of its own (`run_guarded`); without it nothing is read and no start is allowed |

**Left for after G5:** the six parts in `g6_camera_g5.py`: the guarded separate process (own process, empty environment, only its input bytes, draft §3.4), pausing tour, reader, joining two views, planner for up to 20 turns, compiler; the step-limited solver (K); the pictures and the reading at the
end of the solve (draft §3.1: the cube is seen at the start and at the end; so far only the start is built); the G5 code on the pinned list; a check that the stored G5 reading and the six fields made from it
agree; the turn of the whole cube for the second view in the pose log check; a builder for practice lists with cameras; the wording of the gate statement; machine checks with a real tour. Only then `PLANNED` becomes True.

**After the review (`REVIEW_CAMERA_ROUTE_2026-12-24.md`):** each picture is kept in the attempt folder before it is read, without notes (a PNG keeps only its pixels); both checks compare the pictures with the request, the readings of two attempts with each
other, and the views with the pose log; half-written files of a crashed attempt are allowed by exact name and reported; a request has one fixed form (names of views, hashes, numbers).

**Disk space for the pictures** (`INFERENCE`): a picture of 640 x 480 pixels takes about 80 kB as PNG (26 example files of G5: 45 to 108 kB), at most about 0.9 MB. A start needs at most 2 views x 4 cameras x 2 pictures (one to set the exposure, one to read) = 16.

| | expected | upper bound |
|---|---|---|
| one start | 1.3 MB | 15 MB |
| stage R with its repeat, 31 starts | 40 MB | 0.46 GB |
| the same, every solve started twice | 80 MB | 0.91 GB |

The pictures at the end of a solve would double this. All of it fits into the 5 GB that a start asks for.

**Limits:** worker and runner as two real processes ran once (P-220, P-229, `test_d49_camera_processes.py`): five of six cases passed, the sixth found a worker that outlives its runner (repaired, see `V31_CODE_STATUS.md`; not yet shown with real processes). No real picture was ever made. The leak search finds literal copies only: it is a help, not a proof. Both checks were written by
the same author.

## 7. Connecting reader, planner and compiler: which files, which process, which order (`PROPOSAL`; nothing is connected)

Read on `g5-plan-from-camera` (planner `fcccb9a3`, head `515c8236`). D61 is not copied into this branch.

**Two guarded processes, not one.** `FACT`: the guard of D59 (`plan_worker.py`) blocks MuJoCo and allows no file after loading. The compiler needs MuJoCo and the robot model. So the reader and the planner get one process, the compiler another. Neither sees a list, a
run folder, an environment variable or a file name of a solve; only bytes go in and out.

| Process | Program files that it must reach, and that must be pinned | Data files, also pinned |
|---|---|---|
| reader (`read_view`, `finish_reading`) | `src/rubiknetic/perception/`: `__init__`, `camera`, `colour`, `contract`, `cube_model`, `estimator`, `facelets`, `fusion`, `g6_adapter`, `hypothesis`, `occlusion`; D59 `reading_log.py`, `frozen_reader.py` | D59 `reader_settings.json`; the calibration of the rig |
| planner (`plan_from_reading`), may share the process of the reader | D61 `g6_wrapper.py`, `long_planner.py`, `plan_check.py`; D59 `reading_log.py`, `planner_adapter.py`, `camera_planner.py`; `perception/facelets.py`, `g6_adapter.py`; `src/rubiknetic/g6/reading_solver.py`, `cube.py`, `cube_solve`, `cube_logic`; D28 `planner.py`, D22 `graph.py` | D22 `results/reach.json`, `results/graph.json`; D28 `results/coverage_coax_L6.json` |
| compiler (`compile_plan`) | `g6_compile.py` (`compile_from_reading`), `d49_readonly.py`; D28 `compile.py`, `compile_batch.py`, `planner.py` and what they import (D22, D26, D33, D18, D17 …: all in the frozen list of G4); `pilot_r2/check_plans.py` with `make_trials.py` for the static gate | the three files above; robot model, calibration and meshes in `third_party_cad/robot/generated` (their SHA-256 are in every manifest); the plans in `compiled/pilot_d10` and `pilot_r2`, from which the gate takes the start posture |

- `FACT`: today the pinned list holds `reading_solver.py`, `cube_solve`, `g6/cube.py`, `g6_compile.py` and, through G4's frozen list, `planner.py`, `graph.py`, `compile.py`, `compile_batch.py` and `cube_logic`; since 2026-12-24 also the planner's three data files, for every list. **Missing:** everything from D59, D61 and `perception`, two data files
  (`reader_settings.json`, the calibration), `check_plans.py`, `make_trials.py`, and the guard itself. The planner's data are not frozen by G4; G6 now compares them itself (`V31_CODE_STATUS.md`).
- D61 names its files with SHA-256 in every result (`files`). The connection should compare them with the pinned ones.
- D59 and D61 find each other by their folders (`experiments/D59_g5_closed_loop`, `experiments/D61_g6_long_plans`), so both must lie side by side. Module names like `graph`, `run` and `reading_log` are common words: one more reason for a process of their own.

**Order of the merges** (`PROPOSAL`; it follows the rehearsed order of `MERGE_REHEARSAL_2026-12-23.md` on `g7-stranger-test`; nothing here was merged):
1. G4: the user accepts PR3 (it ended with a mechanical PASS under exception V8, **not yet accepted**), the scored run, the sign-off, the freeze.
2. `g6-offline-tools`.
3. `g5-perception-kickoff`, with the renaming of its folder `D52` (point R4 of the rehearsal).
4. `g5-plan-from-camera`: brings D59 and D61.
5. A new branch from that `main` for the connection: the guard with its two processes; `plan_from_reading` = D61's wrapper with `reading_solver.solve_reading` and the two fixed limits; `compile_plan` = `compile_from_reading` with its switch; the pinned list; one test that a program in the guard can
   open neither a run folder nor the environment. Then a review.
6. After G5's work item W-6: the pausing tour. Only then the item in `PLANNED` becomes True, before the first practice solve.

Steps 2 to 4 before step 1 would need the user (question 10 of the rows page).

## 8. What compiling a long plan costs, and the limit of 400 (`FACT` where marked)

**Stored compile times** (`FACT`; time by the clock for each plan, two or three plans at the same time; the CPU time was not recorded; all plans have six turns):

| Batch | Plans | Seconds for each operation: mean (fastest to slowest plan) |
|---|---|---|
| round 2 | 12 | 24.2 (18 to 33) |
| D10 pilot | 6 | 31.3 (26 to 34) |
| k8 batch | 100 | 32.2 (23 to 43) |
| **round 3** | 10 | **44.9** (36 to 54) |

- **Estimate for 95 operations** (`INFERENCE`, time in proportion to the operations): **38 to 51 minutes on a quiet machine, 71 minutes at the speed of round 3, up to 85 minutes at the speed of its slowest plan.** For 99 operations 40 to 53, 74 and 89 minutes. No plan of this length was ever compiled.
- The older figure of this project, 24.2 to 32.2 seconds, leaves round 3 out. **At the speed of round 3 the 40 registered plans (about 3,480 operations) take 43 hours, more than the cap of 40 hours** (draft §6.2; the cap counts CPU time, which is not known). (Proposal: choice P in `G6_OPEN_CHOICES_LISTS_2026-12-24.md`; what a plan that does not compile costs: choice Q.) The caps of the stages hold it: they count with 1.9 times
  32.2, that is 61 seconds.
- `FACT`: the batch of round 3 took 28,954 seconds by the clock, about seven times what its plans explain. Probably the laptop slept or the batch was halted; not looked into.
- With cameras this time passes in the middle of a solve while the simulation stands still, and about 0.7 GB more memory is needed then.

**The limit of 400 holds for the whole plan, not for one step** (`FACT`, `compile.py:583`, `:606-608`, `:650`): the counter starts at zero once for each plan and goes up by one each time a step is tried from one posture of arm A. A plan of 95 steps therefore needs at least 95.

| | Six-turn plans, 128 stored | 95 operations (`INFERENCE`) |
|---|---|---|
| tried steps for each operation | 1.04 to 1.21 on average | about 100 to 115 |
| worst case | 17 more than needed (45 for 28 operations) | about 153, if every part of a long plan were as bad |

- **So the limit is probably not reached in an ordinary long plan. It can be reached** if a late step fits only a posture that was chosen much earlier: the search goes back step by step, with up to four ways at each receive and carry of arm A (131 of 364 such steps in 28 stored plans offered four), and it may then use up 400 without having
  tried the way that works. The plan then fails although a way exists. In six-turn plans this never happened (128 of 128 compiled).
- The frozen compiler does not say that the limit was the cause: it names the step it came as far as. `compile_from_reading` therefore notes `search_limit_reached`, and the report of a failed start says so.
- **A second risk of long plans, probably the larger one:** `FACT`: the compiler checks only at the end whether arm A's joints run on without a jump (P1), and then gives the plan up instead of trying another way. Each further step is one more chance for that. How often it happens over 95 steps is unknown.
- Both limits lie in files frozen by G4. **Recommended:** compile two or three long made-up plans as soon as no other job runs; this answers cost, limit and P1 together. It is part of S1 already (two long plans).
