# Test run on a merged tree, 2026-12-24

Labels: FACT = seen in this run; INFERENCE = concluded from it; PROPOSAL = open. No user decision is recorded or implied here.

## 1. Result

- FACT: all merges and patches of the PASS order went in without a conflict, and **no test failed because of the merge**.
- FACT: 2,917 different tests passed, 5 failed, 20 were skipped. All 5 failures come from the import guard of this run, which blocks MuJoCo. The same 5 fail in the same way on main's code.
- FACT: `tools/post_pr3.sh` lists its 13 steps, its 168 synthetic tests pass, and its own `postmerge` check passes on the merged tree.
- FACT: the D-3 pin on 82 frozen paths is **green** here, not red. It is correct until the freeze series adds three paths (section 4).
- Limit: no test that needs MuJoCo ran, so this says nothing about simulation on the merged tree.

## 2. The tree

Worktree `C:\dev\Rubiknetic_wt_merge_tests`, local branch `rehearsal-merge-2026-12-24` from main `49cac47f`. It is a rehearsal: never pushed, never for main. It is left in place at `a244c294`, clean.

| Order | Merged | Head |
|---|---|---|
| 1 | g4-post-pr3-plan | `2849d71f` |
| 1b | g4-pr3-independent-look | `833272f9` |
| 2 | g4-freeze-prep | `0f0258a4` |
| 3 | g4-d45-inject | `d086e72f` |
| 4 | g4-d45-readings | `f598fe7e`, later `e73f516f` |
| 5 | g4-tour-gif | `e67d2a63` |
| 6 | g4-postpilot-prep | `3c04385f` |
| 7 | g4-freeze-r3 | `acacdb5f` |
| 8 | patches T1, T2, T3, SC1_01, then E4A with E7A | SHA-256 equal to the listed values |

- FACT: `g4-d45-readings` moved during the run. Its new head was merged last, without a conflict. It changes five D45 files. After it, the D45 tests, the freeze-group tests, the `postmerge` check and `--list` were run again; the other tests ran on `d0972711`, the tree just before it.
- FACT: against `49cac47f`, 0 of 41 controller paths changed, and 7 of 82 G4 frozen paths, the seven files the rehearsal page expects.
- FACT: `tools/freeze_groups.py list` ends with exit 0 after every single merge and patch commit, not only at the end.
- The runbook's text edits (R4, E1 to E3) were not made. Branches for G5, G6 and the tech report were not merged.

## 3. Tests on the merged tree

Every process ran alone, with a guard that makes any import of MuJoCo fail.

| Group | Passed | Failed | Skipped |
|---|---|---|---|
| Freeze groups, logging, import graph, post-pilot check | 41 | 1 | 0 |
| D58 (post-PR3 readings, rulings, replay tools) | 210 | 0 | 0 |
| D-3 fault smoke | 29 | 0 | 0 |
| D45 (inject, scorer, three review files) | 247 | 0 | 0 |
| Tour GIF; freeze-commit fill check | 45 | 0 | 0 |
| E9: scored trials, scored run, seed search, memory, rev 3 fill | 123 | 0 | 0 |
| Tools: projection, jobs, lost tours, beacon, recorder, patches, 03R, post-PR2, dry run, archive, queue | 255 | 0 | 0 |
| `tools/test_post_pr3.py` | 168 | 0 | 0 |
| D36 reports | 79 | 0 | 1 |
| G4 verdict, list, criteria, provenance, runner | 578 | 0 | 0 |
| verify_g3, verify_g4, G7 evidence | 114 | 0 | 0 |
| Other tests on main's code (G4 handoff, faults, frames, self-check; D28, D42; cube logic; G3 screens) | 805 | 4 | 19 |
| PR3 kit, D51, D52, D56 | 223 | 0 | 0 |

## 4. Failures and causes

| Test | Cause | On main | Repair |
|---|---|---|---|
| `tests/test_freeze_groups.py::test_collection_guard_blocks_model_building` | needs to import MuJoCo | same | none; run it where MuJoCo is allowed |
| `tests/test_d28_seq_tour_static.py`: `test_p185_seed_guard`, `test_p185_command_line_file_names`, `test_p185_audit_fields_from_fake_inputs` | same | same | none |
| `tests/test_g3_screen.py::test_spec_is_the_environments` | same | same | none |

Two more failed at first because of how I ran them, and passed once that was changed. They are counted as passed:

- `test_frozen_status_reads_real_git_without_rewriting_the_index` fails if `GIT_OPTIONAL_LOCKS=0` is set, because its control needs a plain `git status` that rewrites the index. **Do not set that variable for the test step.**
- `test_tool_is_stdlib_only` (`tools/test_sim_import_graph.py`) fails under the older guard form `sys.modules['mujoco'] = None`, because it looks for that name in the module list. A guard that refuses the import instead does not disturb it.

**The 82 to 85 pin.** FACT: `test_fault_smoke_d3.py` line 298 asserts 82, and the merged tree has 82. INFERENCE: it turns red when the freeze series is applied and stays red until runbook edit P16. Two more pins of this kind are handled by the prepared patches FC2 (`tools/test_post_pr2.py`) and FC3 (`tests/test_scored_g4_runner.py`). A red pin before the series would therefore be a real finding.

No branch needs a repair because of this run.

## 5. The walk script

- FACT: `--list` prints verify, report, rejudge, reading, derive, commit, scope, merge2, postmerge, d3, d45, gif, freeze.
- FACT: the synthetic mode was used only through its own tests, on throwaway repositories. The script was never run on real data.
- FACT: the unchanged `postmerge` block was cut out of the script and run alone on the merged tree: groups exit 0, no uncommitted controller change, variant-B scoring in force, controller diff against the launch commit empty.
- Practical: `tools/test_post_pr3.py` needs about 3.5 minutes on this machine under load. A 160 s limit cut it off, so it ran in four parts.

## 6. Not run

- Anything that needs MuJoCo: the 5 failures above, 15 skipped D28/D42 tests, one scene test in `test_g4_frames.py`, `test_scored_harness.py`, `test_d28_compile_batch_allowed.py`.
- Opt-in or slow tests: the real self-check tour, the G2 re-verification, the long solver batch. One D36 test needs a branch that is not in this tree.
- Test files on main that no merge touches and that are outside the lists: D12 to D15, edge profile, D26, ER9, P2, G3 environment, training and magnets, M1/M2, scored M4 to M7 and G2, two D51 option and probe tests.
- `test_d59_loop.py`, `test_d49_camera_processes.py`, `test_d49_review_v31_code.py` (forbidden).
- The freeze series S, the D-3 run, the D45 run and the freeze itself.
- The tests were not repeated on each single branch: no failure was left that needed it. Failures were compared with main's code.

## 7. Method notes

- The `.git` file of the rehearsal worktree now holds a relative path, so that git in WSL can read it. Nothing else depends on it.
- Three D36 tests need the git-ignored robot model. For them the folder was linked for reading, and the link was removed afterwards; they passed.
- Three of my commands ran past the time limit and went to the background. I stopped them and ran the work again in smaller parts.
