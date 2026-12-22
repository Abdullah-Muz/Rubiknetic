# Rehearsal after PR3, part 4: the steps changed after the reviewer's closure check (2026-12-22 night; `PROPOSAL`; UNSCORED; nothing applied)

Written after PR3 launched (17:16:02Z, `main` `49cac47`) and before any PR3 record was read. It answers the closure
check of `docs/REVIEW_FREEZE_FIXES_2026-12-22.md` (`38cf6268`: 14 of 15 findings closed, N1-N8 open; the N-R3-7
choice confirmed) and rehearses only the changed steps. Inputs: `main` `49cac47` with the six branches merged
(`g4-post-pr3-plan` `38cf6268`, `g4-freeze-r3` `df37c51c`, the others as in part 3), T1-T3 and SC1_01
(`m2state` `f9331da3`), plus the uncommitted Task-G files of both worktrees read by absolute path. Labels: `FACT`,
`INFERENCE`.

**Conditions (`FACT`).** One throwaway clone (Windows git, `--shared`, push URL invalid) with extra worktrees, deleted
afterwards; git steps in Git Bash. Python in WSL only, one process at a time, `OMP_NUM_THREADS=1`, `-B`, at least
4 GB available before each start (9-11 GB seen), a `sitecustomize.py` guard that refuses any `import mujoco` (it logged no import).
Nothing under `pilot_r3/run` or `pilot_r3/logs` read or listed; `PILOT_DONE` absent at every `test -e`.

## 1. N1: the compute-cap texts as two prepared variants

| Step | Result |
|---|---|
| RW4A on RB (the review branch's first round), `--check` and `--index` | applies |
| RW4B with `⟦CAP_H⟧` filled as 150, instead of RW4A | `--check` passes |
| FC4A after the 3b checkout on `main` | applies |
| FC4B filled with 150.0, instead of FC4A | `--check` passes |
| `tests/test_scored_g4_runner.py` on RB + FC4A (whole file) | **126 passed**, 0 failed, 0 skipped (350 s, peak RSS 71 MB) |
| the same file, `-k compute`, on RB + FC4B filled with 150.0 | **3 passed** (`COMPUTE_CAP_H == 150.0` pinned; the constant line and the test pin hold the filled value) |

FC4A/FC4B change only `run.py` and `tests/test_scored_g4_runner.py` (RB's paths), RW4A/RW4B only the candidate, so
the RB checks and the staged-set check still pass with them (section 2, case R, ran with RW4A on the branch and FC4A
staged). The runner's line at the cap now starts `REPORT-AND-CONTINUE`; nothing else in the runner changes (it
already only logged).

## 2. N3, N4: the RB checks, split, and the undo

On `main` after the P12 branch (RB = S + SC1_02 + FC1-FC3, then RW4A, then the copy over the draft) and three
stand-in commits (D-3 record, rows P-229-P-231), with an **untracked** stand-in D45 record in the tree. The commands
are those of `FREEZE_COMMIT_EDITS.md` 2.0 step 3, run as written.

| Case | 3a (before S) | 3b (after S) | Staged-set check (before `fill_check.py`) |
|---|---|---|---|
| R, the real order | 0 | 0 (then the checkout) | 0 with the listed `scored_trials.json` staged |
| R + `README.md` staged | | | **1**, `EXTRA` = `README.md` |
| R + `README.md` modified, not staged | | | **1** |
| `seq_tour.py` (controller) staged after S | 0 | **1**, `EXTRA` = `experiments/D28_g4_planner/seq_tour.py`, nothing checked out | |
| `run.py` edited after S, not staged | 0 | **1** | |
| the listed `scored_trials.json` staged early | 0 | 0 | |
| `main` changed an RB path (`verdict.py`) after RB^ | **1**, nothing staged | | |
| `main` changed the candidate after RB^ | **1**, nothing staged | | |
| tracked tree dirty (`README.md`) | **1**, nothing staged | | |
| the branch also changed a third file | **1**, nothing staged | | |
| R again | 0 | | |

Undo, after each stop past 3a and once after the full case R (19 files staged): `git reset --hard HEAD` left 0
tracked changes, `HEAD` unmoved, `seq_tour.py` equal to `HEAD`, and the untracked record byte-identical (SHA-256
prefix compared). No history was rewritten.

## 3. N5, N6: false refusals, clearer message

LS1-LS3 regenerated on `m2state`: each refusal still lists the processes (pid and command line) and now adds "A viewer
such as less or tail naming a project file, or a shell started with the project venv active, counts too: close it
or deactivate the venv, then start again." The filter is unchanged. `experiments/E9_scored_g4/test_run_scored.py` with
LS3 (the refused cases now also check the advice): **32 passed**; `bash -n` OK on the four launchers. SHA-256:
LS1 `685d30c9…`, LS2 `ae0d3c66…`, LS3 `3a166ccd…`, LS4 unchanged `8e25bc2a…`.

## 4. N8

After E4A + E7A on the merge-2 state, `docs/G4_POST_PILOT_RUNBOOK.md` lines 544 and 546 hold the "keep the N-R3-7
item" text (row E4 of `FREEZE_COMMIT_EDITS.md` section 3).

## 5. Tests on the branches (named files)

`g4-post-pr3-plan`: `tools/test_post_pr3.py` (the freeze STOP: cap decision first, 3a before the series, 3b, the undo, FC4, the staged-set check twice, the D-3 STOP's LS1-LS3 line), `tools/test_compute_cap_projection.py` (+1: the unrounded total is printed and decides) and `tools/test_project_jobs.py` (LS1-LS3 still source the helper; LS4 byte-identical): **84 passed**, 0 failed (367 s, one process). `bash -n tools/post_pr3.sh` OK. `g4-freeze-r3`: no code changed there in this round (`fill_check.py` unchanged; the `⟦FILL: cap row⟧` and `⟦CAP_H⟧` markers fall under its "no `⟦`" rule, 41 tests in part 3).

## 6. Deviations (`FACT`)

1. The first launch of the rehearsal script was stopped by me within seconds: it would have run on the clone's
   `rbstate` branch instead of `main`. It had not created the worktree yet; the clone was reset to `main` and the
   script, now with a branch check, run again.
2. A Git-only rehearsal script and one WSL pytest run overlapped in time (Windows git and one Python process).
