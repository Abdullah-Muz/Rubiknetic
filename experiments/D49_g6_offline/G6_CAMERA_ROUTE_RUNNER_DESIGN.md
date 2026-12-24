# G6: how the camera route changes the runner

2026-12-24. DESIGN ONLY; nothing here is built; NOT IN FORCE. Points A, B and D of `G6_OPEN_CHOICES_LISTS_2026-12-24.md`. Everything is a `PROPOSAL` unless marked. G5 files were read on `g5-plan-from-camera` (`491d7e07`) and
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
| plan from a reading | `D59/camera_planner.py`, schema `d59-g5-camera-plan-v2`: `schema, reading_id, reading_sha256, action, reason, used, read_state, solver, plan, compiled`; plan: `start_grasp, already_done, cost, steps, unrun_edges, turns, edge_set` | exists, **but stops above 6 turns (`MAX_CAP = 6`)**; G6 needs up to 20 and the solver rule of each stage. G6 needs its own solver step |
| guarded process | `D59/plan_worker.py --readings DIR --out DIR` | exists; its list of allowed files must include G6's solver tables |
| saved pictures | `D59/frame_store.py`: entries `scene`, `frame` (`k, view, camera, kind, sim_time, exposure, clean_sha256, seen_sha256`, ...), `none` | exists; never used with real pictures |
| compiler for such a plan | `D59/planner_adapter.py`, `Compiler.compile(plan_result)` | **only a declaration**; every plan says `NOT_COMPILED` |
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

1. **After a crash from outside** the solve begins again and reads again. Recommended: the second reading must equal the first, byte for byte; otherwise the solve has failed. Both are kept.
2. **The repeat run:** must pictures be equal bit for bit? `ASSUMPTION`: rendering repeats exactly on the same machine; never tested. Recommended: reading and plan must be equal; different picture hashes are reported.
3. **Building the first part now** changes seven pinned files. No preparation solve exists yet, so nothing is lost. The last part changes pinned code again, so `PLANNED` keeps the preparation solves waiting for it.
