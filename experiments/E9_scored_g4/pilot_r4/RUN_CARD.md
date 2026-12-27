# Run card: G4 practice round 4 (PR4)

**The user has said yes (P-281 to P-283, 2026-12-27).** UNSCORED. Rules: `experiments/D67_g4_round4/DESIGN_ROUND4.md`.

Every step runs in **its own window**, never inside a Claude session. Press the Windows key, type *PowerShell*, open it, then paste the line. The window must stay open until its last line. One simulation of *this* project at a time. The user's other project may run beside it (P-281). Close other large programs first.
**Main is not touched.** Everything runs in a clone of its own, `C:\dev\Rubiknetic_pr4_run`. A copy made by Windows git (a worktree) does not work: git inside Linux cannot read it.

| Step | What | Hours | Line for PowerShell |
|---|---|---|---|
| 1 | Make the clone (once), with the robot's model files. **It takes longer than 10 minutes on drive C: start it without a time limit;** if it was cut off, delete the unfinished folder first | 0.3 | `wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_round4/experiments/E9_scored_g4/pilot_r4/make_clone.sh` |
| 2 | **Proof run A.** Must end with `EQUAL` | 2.4 (2 to 4) | `wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic_pr4_run -- bash experiments/E9_scored_g4/pilot_r4/run_proof_a.sh` |
| 3a | The ten plans, gate, list, second forecast | 2.1 | the same with `compile_plans.sh` |
| 3b | All gaps, also where arm A is off its plan because of the angle. Must end with `ALL GAPS IN ORDER`. Tried on one plan | 0.4 | the same with `measure_gaps.sh` |
| 4 | Every check, nothing is started | 0 | the same with `run_pilot.sh --check` |
| 5 | **The ten tours** | 23.4 (19 to 33) | the same with `run_pilot.sh` |
| 6 | Reports and reading, no simulation | 0.3 | the same with `after_round.sh` |

**Between the steps the coordinator commits in the clone and pushes from there with Windows git** (`git -C C:\dev\Rubiknetic_pr4_run ...`; each program prints which files): after 2 the result `proof_a/RESULT.json`; after 3a plans, list and second forecast; after 3b the gaps. The seeds are searched once more in all branches before 3a. The programs refuse if this is missing.

## Git between the steps (PowerShell, Windows git, never while a program runs in the clone)

First line of every block: `cd C:\dev\Rubiknetic_pr4_run`

After proof run A said `EQUAL` (the first two lines bring in the texts of the approval; they change no program, so the result stays valid):
```
git fetch C:/dev/Rubiknetic g4-round4-kit
git merge --ff-only FETCH_HEAD
git add experiments/E9_scored_g4/pilot_r4/proof_a/RESULT.json experiments/E9_scored_g4/pilot_r4/proof_a/run_*
git add -f experiments/E9_scored_g4/pilot_r4/logs/proof_a.log
git commit -m "PR4: proof run A EQUAL (UNSCORED; development)"
git push origin g4-round4-kit
```
After the plans (`compile_plans.sh` ended with "Next: commit and push"):
```
git add experiments/D28_g4_planner/results/compiled/pilot_r4 experiments/D28_g4_planner/results/compile_pilot_r4_k8x568.json experiments/D28_g4_planner/results/compile_pilot_r4.log
git add experiments/E9_scored_g4/pilot_r4/compiler_commit.txt experiments/E9_scored_g4/pilot_r4/plan_check.json experiments/E9_scored_g4/pilot_r4/trials.json experiments/E9_scored_g4/pilot_r4/beside/angles.json
git commit -m "PR4: ten plans, trial list, second forecast (UNSCORED)"
git push origin g4-round4-kit
```
After the gaps (`ALL GAPS IN ORDER`); this is the launch commit, nothing is committed in the clone after the first start:
```
git add experiments/E9_scored_g4/pilot_r4/gaps.json experiments/E9_scored_g4/pilot_r4/gaps_aimed.json experiments/E9_scored_g4/pilot_r4/gaps_paths.json.gz
git commit -m "PR4: gaps of the ten plans (UNSCORED)"
git push origin g4-round4-kit
git status --short --untracked-files=no
git rev-parse HEAD origin/g4-round4-kit
```
The last two lines must show nothing, and twice the same number.

## What stops the work

| Seen | Then |
|---|---|
| Proof run A says `DIFFERENT` or breaks off with a program error | **no round.** Main stays as it is. Back to the coordinator and the user. Killed from outside: start it again |
| A plan cannot be made or fails the gate | back to the user; no seed is skipped |
| `STOP, THE USER DECIDES` in 3b | something touches, was not measured, is closer than 5 mm, or arm A cannot reach a turned target. The user decides about the whole round; no plan is exchanged, no angle made smaller |
| `REFUSED: ...` | the line says why; nothing was started |

## While the tours run

- **If it breaks off, for whatever reason: the same line again.** The program itself works out the cause from its own lines and the system's, writes it down, and says whether another start is allowed (at most 6, the planned stop included; not after two breaks in the same tour that did not clearly come from outside). Nobody has to judge that.
- **Do not wait longer than 7 days** with starting again: the round is then incomplete.
- **To give the round up** although another start is allowed: the same line with `run_pilot.sh --end "the reason"`. It is then incomplete, or failed if a finished tour had failed.
- One break costs at most the tour that was flying (1.7 to 3.6 hours). Finished tours are never flown again.
- It needs 4 GB of free memory to start and waits up to 6 hours for it.
- The first stop, right after the first tour, is on purpose; it goes on by itself.
- **Nobody opens a record before the end.** The lines on the screen may be read: name of the tour, time, and whether the robot stopped (`safe_stop=`). A stop means that the round has failed; the run still goes on.
- Ctrl-C stops it cleanly. Closing the window also only costs the tour that was flying.
- The end is `All tours have been flown` or `INCOMPLETE`. Then step 6.

## Dry run (no simulation)

`bash experiments/E9_scored_g4/pilot_r4/dry_run.sh` in the clone goes the whole way with made-up records: refusals, the planned stop, a kill for memory, a crash, a closed window, no memory, a round given up, a pass, a failed tour, an incomplete round. About three minutes. In its reports the section `e_carry_slip` shows `StopIteration`: the made-up robot model is empty. With the real model that section works, as in round 3's report.
