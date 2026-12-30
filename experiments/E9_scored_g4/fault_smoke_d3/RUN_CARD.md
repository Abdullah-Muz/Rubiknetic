# Run card: the five planned-fault tours D-3 (round 4 version)

**NOT APPROVED. Nothing here may be started before (1) the freeze has been made and (2) the user has allowed D-3 in a row of its own** (order: P-290). UNSCORED. How the results are read: `D3_READINGS_BEFORE_RUN.md`, written before the tours.

Every step runs in **its own window**, never inside a Claude session. Press the Windows key, type *PowerShell*, open it, then paste the line. The window must stay open until its last line. One simulation of *this* project at a time. Close other large programs first.
**Main is not touched.** Everything runs in a clone of its own, `C:\dev\Rubiknetic_d3_run`, on the branch `g4-d3-run`.

| Step | What | Hours | Line for PowerShell |
|---|---|---|---|
| 0 | The freeze is on `main`; the row (below) too. The coordinator makes the branch from exactly that commit and pushes it | | `git -C C:\dev\Rubiknetic push origin main:refs/heads/g4-d3-run` |
| 1 | Make the clone (once), with the robot's model files. **Longer than 10 minutes: start it without a time limit;** if it was cut off, delete the unfinished folder first | 0.3 | `wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/fault_smoke_d3/make_clone.sh` |
| 2 | The five plans, plan gate, list | 1.0 | `wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic_d3_run -- bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh --approval P-NNN` |
| 3 | All gaps, also with the turned hand. Must end with `ALL GAPS IN ORDER` | 0.3 | the same with `measure_gaps.sh --approval P-NNN` |
| 4 | Every check, nothing is started | 0 | the same with `run_smoke.sh --approval P-NNN --check` |
| 5 | **The five tours** | **4.2** (3 to 8) | the same with `run_smoke.sh --approval P-NNN` |
| 6 | Reports and reading, no simulation | 0.2 | the same with `after_tours.sh` |

`P-NNN` is the number of the row. **All together about 6 hours, 5 to 10 beside other work** (section "Hours" of the README).

## The rows

**Two rows can let D-3 fly, and the programs know them by one fixed first sentence, letter by letter.** On 2026-12-30 there is neither.

1. **The start** (always). It allows plans, gaps and tours, all five, at one freeze commit (all 40 digits):
```
| P-NNN | **D-3 may be started:** all five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5), with their plans and gaps, at freeze commit `<40 digits>`. Question, YYYY-MM-DD: "..." Answer: "..." ... | APPROVED by the user YYYY-MM-DD |
```
2. **The gaps** (only after `STOP, THE USER DECIDES`, and only if he accepts them). `run_smoke.sh --approval P-NNN --check` prints the first sentence with the right checksums and the number. The row stands after the first one. Then every start is called with `--approval P-NNN --gaps P-MMM`:
```
| P-MMM | **D-3 may go on with its gaps as measured:** gap file `<64 digits>`, plans `<64 digits>`, N named. Question, YYYY-MM-DD: "..." Answer: "..." ... | APPROVED by the user YYYY-MM-DD |
```

What such a row must not hold after its first sentence, wherever it stands, **the question and the answer included** (the programs refuse it):
- **these words:** only, not yet, nobody, no one, unless, until, except, if, but, provided, condition, conditional, withdraw, withdrawn, revoked, postponed, instead, standing approval, P-214. In the answer also: no, not, after, when, one, first. It must begin with "Yes" or "Approved". An answer with a condition is no plain yes: ask again. Never change what the user has said;
- **a second hash in backticks** (7 to 64 digits). Name other commits without backticks or in another row;
- a date that does not exist, lies in the future, or a question younger than the decision.

**What ends its force:** any later row that decides something and names it or D-3 (every status other than RECORDED or DONE; the row about the gaps does not count), and any later RECORDED row that names it or D-3 and holds withdr..., revok..., amend..., supersed..., replac..., cancel..., postpon..., "no longer", "not in force", "taken back" or void. Then a new row of the start is needed. So write the start **after** all other decisions about D-3, and in later notes say "no other plan was taken" instead of "no plan was replaced".
A row can still lie (`INFERENCE`): no program sees whether the user was really asked.

## Git between the steps (PowerShell, Windows git, never while a program runs in the clone)

First line of every block: `cd C:\dev\Rubiknetic_d3_run`

After the plans:
```
git add experiments/D28_g4_planner/results/compiled/smoke_d3 experiments/D28_g4_planner/results/compile_smoke_d3_k8x568.json
git add -f experiments/D28_g4_planner/results/compile_smoke_d3.log
git add experiments/E9_scored_g4/fault_smoke_d3/compiler_commit.txt experiments/E9_scored_g4/fault_smoke_d3/plan_check.json experiments/E9_scored_g4/fault_smoke_d3/trials.json experiments/E9_scored_g4/fault_smoke_d3/compile_provenance.json experiments/E9_scored_g4/fault_smoke_d3/plan_summary.json
git commit -m "D-3: five plans and the trial list (UNSCORED)"
git push origin g4-d3-run
```
After the gaps (`ALL GAPS IN ORDER`); this is the launch commit, nothing is committed in the clone after the first start:
```
git add experiments/E9_scored_g4/fault_smoke_d3/gaps.json experiments/E9_scored_g4/fault_smoke_d3/gaps_aimed.json experiments/E9_scored_g4/fault_smoke_d3/gaps_paths.json.gz
git commit -m "D-3: gaps of the five plans (UNSCORED)"
git push origin g4-d3-run
git status --short --untracked-files=no
git rev-parse HEAD origin/g4-d3-run
```
The last two lines must show nothing, and twice the same number.

## What stops the work

| Seen | Then |
|---|---|
| A plan cannot be made, fails the gate, or has no operation for its fault | back to the user; no other draw is taken |
| `STOP, THE USER DECIDES` in step 3 | something touches, was not measured, cannot be reached or is closer than 5 mm. Commit and push the gap files all the same, then the user decides; no plan is exchanged. If he accepts: the second row (above) comes to `main`, and in the clone `git fetch origin main`, `git merge --no-edit FETCH_HEAD`, `git push origin g4-d3-run`; the programs then check again that nothing else has changed |
| `REFUSED: ... changed since the freeze`, `... since round 4 has flown`, or `... round 4 flew with ...` | the clone does not hold the frozen code, or Python, MuJoCo, NumPy or SciPy is another version. Do not repair it there; back to the coordinator |
| any other `REFUSED: ...` | the line says why; nothing was started |

## While the tours run

- **If it breaks off, for whatever reason: the same line again.** Finished tours are kept and never flown again; one break costs at most the tour that was flying (TF1 about 2 hours, the others under one). The program works out the cause itself and says whether another start is allowed (at most 6; not after two breaks in the same tour that did not clearly come from outside).
- The laptop may sleep; the tour goes on by itself afterwards (`FACT`: twice in round 4, twice in D45).
- It needs 4 GB of free memory to start and waits up to 6 hours for it; 2 GB before each tour; 10 GB of disk.
- **To give up** although another start is allowed: the same line with `--end "the reason"`.
- `safe_stop=` in a line of TF2 to TF5 is **what should happen**; in the line of TF1 it means that the tour has failed. The run goes on either way. **Nobody opens a record before the end.**
- `measure_gaps.sh` may be closed at any time, too: the same command goes on.
- Ctrl-C stops it cleanly. Closing the window also only costs the tour that was flying.
- The end is `All five tours have ended` or `INCOMPLETE`. Then step 6. If a tour has broken off from inside, its reading says so and names the causes: that is a finding, not a gap in the list.
- **Nothing is committed in the clone between the first start and step 6:** step 6 refuses another commit, because the judges and the page of readings must be those of the start.

## Dry run (no simulation)

In a clone made by Linux: `python -B -m pytest -q -p no:cacheprovider experiments/E9_scored_g4/fault_smoke_d3` goes the whole way with made-up records: every refusal, a kill for memory, a crash, no memory, given up, five passes, failed tours, an incomplete run. In its reports the section `e_carry_slip` shows `StopIteration`: the made-up robot model is empty.
