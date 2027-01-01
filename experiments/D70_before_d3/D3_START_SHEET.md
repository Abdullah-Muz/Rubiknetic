# Start sheet: D-3, then the scored run

2027-01-01. **Nothing here is approved. Each of the two needs the user's own yes, asked separately.** Short form of `../E9_scored_g4/fault_smoke_d3/RUN_CARD.md` and `../E9_scored_g4/patches/r4/FREEZE_PROCEDURE_R4.md` (steps 15 to 17), with what `READINESS.md` found. Lines for PowerShell unless it says otherwise. Freeze commit: `caa08d32bbc847d142f4116644d160e6597dde91`.

# Part A: D-3, the five practice tours with planned faults

## 1. Before asking

1. Step 13 has passed **in full** and its row, with the words `STEP 13: PASS` and `caa08d32`, is on GitHub's `main`. Look (Git Bash, in the main folder): `grep -E '^\| P-[0-9]+ \|' docs/DECISION_LOG.md | grep -F 'STEP 13: PASS' | grep -F caa08d32`. Nothing printed: stop.
2. No other program of this project runs in WSL.
3. **The repaired kit is on `main`** (branch `g4-before-d3`; READINESS, "Repaired afterwards"). Without it the row below is refused, because its words are the repaired ones, and the limits named in section 4 do not exist. The kit's tests run before the row is entered (READINESS, finding 10).

## 2. Question and row

The question, word for word (`LOG_ROW_DRAFT.md`):

> May I start the five practice tours with planned faults (D-3) in the Rubiknetic project, with the frozen program, on this laptop in a window of its own? It is about six hours of computing, up to ten beside other work. There is one tour for each of the five faults, so they show that nothing breaks, not how often the robot handles a fault, and they do not count for the final test. First I make the five plans. If in one of them something touches or comes closer than 5 mm, I stop and ask you, and no plan is exchanged. A tour that is interrupted is flown again, a finished one never; after six starts, or two breaks in the same tour that did not clearly come from outside, I stop. If a tour fails, the final test does not start; we find the cause, then you choose, as you have decided already. Before every start a program checks that nothing that flies or judges has changed since the freeze.

**To be said in the same message, beside the question** (`PROPOSAL` of the second reader; the question and the row stay as they are):
- No planned-fault tour has flown with today's robot. By twist alone one of the five fails with a chance of roughly 5 to 10 % (`INFERENCE`, readings page, section 3); whether the robot handles the faults is not in that number. **Any failure holds the final test back,** and if the robot's program then has to change, a new practice round and a new freeze come first.
- The five sequences are not new: their seeds were flown before, with other plans.
- A plan that cannot be made, fails its check or has no place for its fault comes back to the user, too.
- A break caused by our own program is told, but does not count as a failure if the tour passes afterwards; in the final test one such crash ends the test. Whether it should weigh more here is open (question 8).
- The yes also settles questions 2, 3 and 7 of the readings page: the 5 mm stop, up to six starts, and a stricter check than decided before.
- Two windows stay open (tours and recorder); every start needs the internet. Plans, records and logs go to the public repository, branch `g4-d3-run`.

**Plain yes:** yes, ok, okay, approved, go ahead, do it, start it, also two joined ("yes, go ahead"). Anything else, for example "yes you may" or "sure": ask again; never change what he said.

**The row. It goes directly behind the row P-15, as the LAST row of the table; behind P-312 it is refused (READINESS, finding 1).** Letter by letter; replace only `P-NNN`, `<DATE>` (twice: question, decision) and `<ANSWER>`. No bold and no brackets in the last field.

```
| P-NNN | **D-3 may be started:** all five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5), with their plans and gaps, at freeze commit `caa08d32bbc847d142f4116644d160e6597dde91`. Question, <DATE>: "May I start the five practice tours with planned faults (D-3) in the Rubiknetic project, with the frozen program, on this laptop in a window of its own? It is about six hours of computing, up to ten beside other work. There is one tour for each of the five faults, so they show that nothing breaks, not how often the robot handles a fault, and they do not count for the final test. First I make the five plans. If in one of them something touches or comes closer than 5 mm, I stop and ask you, and no plan is exchanged. A tour that is interrupted is flown again, a finished one never; after six starts, or two breaks in the same tour that did not clearly come from outside, I stop. If a tour fails, the final test does not start; we find the cause, then you choose, as you have decided already. Before every start a program checks that nothing that flies or judges has changed since the freeze." Answer: "<ANSWER>". With it questions 2, 3 and 7 of `experiments/E9_scored_g4/fault_smoke_d3/D3_READINGS_BEFORE_RUN.md` are answered as the question words them; what a failed tour means was decided before (P-300 (5)); the stricter check goes beyond P-201 (1). UNSCORED. NOT covered: a flight in spite of a named gap (a row of its own), the scored run | APPROVED by the user <DATE> |
```

**Check before every push to `main`, from this row until the reading (step 7) is done** (also for rows about G5 and G6; any Python, in the folder whose log is to be pushed):
```
python -B experiments/E9_scored_g4/fault_smoke_d3/approval.py start P-NNN --log docs/DECISION_LOG.md
```
It must print the freeze commit, `caa08d32...`; with a gaps row add `--gaps-row P-MMM`. Words that end the approval: D-3, planned fault, fault tours, practice tours, 28135/37/39/41/43, TF1 to TF5, `caa08d3`, the row's own number. **The gate table below the decisions counts, too:** it stands behind every row. If its line on G4 is brought up to date (it is out of date since December), it must not say "planned-fault", "practice tours", D-3 or `caa08d3`, whether that is done before or after the start row; "practice round 4" and "frozen (P-312)" are harmless. A note about D-3 itself begins `**D-3, for information only:**` and has the status `RECORDED`.

## 3. The steps

| # | What | Line | Time (source) |
|---|---|---|---|
| 0 | row pushed to `main`; then the branch | `git -C C:\dev\Rubiknetic push origin main` and `git -C C:\dev\Rubiknetic push origin main:refs/heads/g4-d3-run` | minutes |
| 1 | the clone; no time limit | `wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/fault_smoke_d3/make_clone.sh` | 15 to 20 min (2.5 GB took 9 min today, plus the files on drive C) |
| 2 | recorder, **second window**, stays open | `wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic_d3_run -- /home/fwdev/.venvs/rubiknetic/bin/python -B tools/scored_run_recorder.py --out /mnt/c/dev/g4_d3_evidence/recorder.jsonl --results /mnt/c/dev/Rubiknetic_d3_run/experiments/E9_scored_g4/fault_smoke_d3/run/results --stop-when /mnt/c/dev/g4_d3_evidence/STOP` | prints nothing; the file grows every 30 s |
| 3 | five plans, **first window** | `wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic_d3_run -- bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh --approval P-NNN` | 1.0 to 1.3 h (751 s per plan in round 4, 923 s in P-307) |
| | commit and push: run card, "After the plans" | | |
| 4 | gaps; must end `ALL GAPS IN ORDER` | the same with `measure_gaps.sh --approval P-NNN` | 2 to 15 min (30 plans took 10 min on 12-31) |
| | commit and push: run card, "After the gaps"; the last two lines must show nothing, and twice the same number | | |
| 5 | every check, starts nothing | the same with `run_smoke.sh --approval P-NNN --check` | about 5 min (`git status` on drive C took 4 min today) |
| 6 | **the five tours** | the same with `run_smoke.sh --approval P-NNN` | 4.2 h, 3.1 to 5.2, up to 8 beside other work (kit README, from round 4's seconds per step) |
| 7 | reading, no simulation | the same with `after_tours.sh` (no `--approval`) | 10 min |
| 8 | commit in the clone (below); end the recorder: `New-Item C:\dev\g4_d3_evidence\STOP` | | |

**Together about 6 to 7 hours, up to 10.** Memory: 4 GB free at the start (it waits up to 6 h), 2 GB before each tour; a tour needs about 0.7 GB (679 to 709 MB in round 4), the compiler about the same. Disk: 10 GB (317 GB free on C today). The laptop may sleep.

After step 7, in `C:\dev\Rubiknetic_d3_run`:
```
git add experiments/E9_scored_g4/fault_smoke_d3/run experiments/D36_pilot_report/results
git add -f experiments/E9_scored_g4/fault_smoke_d3/logs
git commit -m "D-3: records, logs and reading of the five planned-fault tours (UNSCORED)"
git push origin g4-d3-run
```
`git add -f`, because `.gitignore` leaves out every folder called `logs`. **Nothing is committed in the clone between the first start and step 7.**

## 4. When something stops

| Seen | What it means, what to do |
|---|---|
| `P-15, later than P-NNN ...` | the row stands in the wrong place: move it behind P-15 |
| `P-MMM, later than P-NNN ...` / `GitHub's main does not allow D-3` | another row names the matter. **Before the first start:** write the start row once more behind it, same words, new number, new branch and clone. **After the first start:** only rewording the other row on `main` helps (new commit that says so); do not touch the clone |
| `is not the draft ... letter by letter` / `not one of the plain yeses` | typing, or ask the user again |
| `cannot be read` / `not there after 120 seconds` | internet; same line again, slow line: `... -- env D3_FETCH_S=600 bash experiments/...` |
| `this commit is not on GitHub yet` | push from the clone |
| `another simulation ... is running` | wait for it; the lines below name it |
| `changed since the freeze`, `since round 4 has flown`, `round 4 flew with` | not the frozen code or other versions. Do not repair; back to the coordinator |
| `... exists; nothing is written over` in step 3 | the plans were broken off. In WSL, in the clone: `rm -rf experiments/D28_g4_planner/results/compiled/smoke_d3; rm -f experiments/D28_g4_planner/results/compile_smoke_d3_k8x568.json experiments/E9_scored_g4/fault_smoke_d3/compiler_commit.txt experiments/E9_scored_g4/fault_smoke_d3/plan_check.json`, same line again. **Only if no five finished plans are there and nothing was committed.** The same draw gives the same plan |
| step 3 ends with `No plan is at fault` (exit 3) | the compiler gave no sign for an hour (its worker was killed), or `AN ERROR OF OUR OWN`. The line says what to remove; same line again; tell the user. Very busy laptop: `... -- env D3_SILENT_S=7200 bash experiments/...` (whole seconds, 3600 or more) |
| `a plan fails the plan gate`, or a plan cannot be made | the user; no other draw |
| `STOP, THE USER DECIDES` | commit and push the gaps, then the second question and row (`LOG_ROW_DRAFT.md`, 2), **also behind P-15 and behind the start row**; then `--gaps P-MMM` in every start |
| `starts.py: ... JSONDecodeError` | a torn last line after a power cut: the lines under "A torn line" in the run card, then the same line again; the report says so |
| `INCOMPLETE` / `tour ... broke off twice` | no further start; step 7, then the user |

**Power cut, closed window, Ctrl-C, low memory:** first the recorder again (same line), then the same line again. Finished tours stay; at most the flying tour is lost. Six starts in all. `measure_gaps.sh` goes on by itself. Low memory: it waits; close large programs.

## 5. Reading

Before the end nobody opens a record. `safe_stop=` is right for TF2 to TF5 and a failure for TF1.

| Last word | Then |
|---|---|
| `ALL FIVE PASSED` | **if `STARTS THAT BROKE OFF` stands below it, that is told in the same sentence,** above all "inside" and "not known": the word does not count them, and whether it should is open (question 8 of the readings page). It shows that nothing breaks, not how often (one tour per fault; five of five fits a failure rate up to 45 %) |
| `NOT ALL PASSED` | **the scored run does not start.** We find the cause, the user chooses (P-300 (5)). No tour is flown again |
| `THE USER DECIDES`, `NOT CLEARLY FROM OUTSIDE`, `INCOMPLETE` | the user is asked before the scored run (P-303 (1)) |

To be said with TF5 if printed: `NEEDS THE WATCH`. `report.py` says FAIL for kill-and-resume; that is no finding (kit README).

# Part B: the scored run of 30 tours

**Conditions, which no program checks:** step 13 passed (row); D-3 `ALL FIVE PASSED`, or the user has decided; its result is a row; the user's yes to **this** run.

## 1. Row (draft; nobody has been asked)

No program reads it. Place: behind P-15, like the others. Numbers: chance from P-311; hours below.

> PROPOSAL for the question: "May I start the scored G4 test in the Rubiknetic project now: 30 tours with the frozen program, on this laptop in two windows that stay open, about 50 to 55 hours of computing? All 30 must pass, the chance is about even at best, and the result counts whatever it is. After the first start nothing can be repaired. An interruption from outside is resumed, at most six starts in all; one crash of our own program, or a second interruption without a shown cause (a window closed by hand counts), ends the test as not passed."

```
| P-NNN | **The scored G4 run may be started**, at freeze commit `caa08d32bbc847d142f4116644d160e6597dde91`. Conditions met: step 13 (P-<ROW>), D-3 (P-<ROW>: <WORD OF THE READING>). Asked (<DATE>): "<QUESTION AS ASKED>" Answer: "<ANSWER>". Covered: one scored run with its re-runs by §7.3 and §7.6. NOT covered: a second scored run, any change of a rule | APPROVED BY THE USER (<DATE>) |
```

## 2. Before the start

1. `C:\dev\Rubiknetic` on `main`, pushed, no changed file, no untracked file in a frozen path. **From now until the verdict nobody edits, merges or switches there;** rows are written in another worktree.
2. Branch `g4-scored-evidence` with a worktree of its own: §7.3 wants the cause of a break committed there before a resume.
3. D-3's recorder is ended. `C:\dev\g4_scored_evidence\STOP` does not exist. Windows updates paused.

## 3. The steps

| # | What | Line |
|---|---|---|
| 1 | recorder, second window; `--max-hours` is 240: after ten days start it again | `wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic -- /home/fwdev/.venvs/rubiknetic/bin/python -B tools/scored_run_recorder.py --out /mnt/c/dev/g4_scored_evidence/recorder.jsonl --results /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/results --stop-when /mnt/c/dev/g4_scored_evidence/STOP` |
| 2 | **the run**, the user's own window, no wrapper around it | `wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic -- env G4_FREEZE_COMMIT=caa08d32bbc847d142f4116644d160e6597dde91 bash experiments/E9_scored_g4/run_scored.sh` |
| 3 | after `complete`: every lost tour again, then the two fixed ones; recorder still on | in `/mnt/c/dev/Rubiknetic` (WSL), one after the other: `PYTHONPATH=$PWD/src /home/fwdev/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/selfcheck.py rerun experiments/E9_scored_g4/results G4-1/s33000 --as-runner-worker`, then `G4-1/s33001`. Each must say `IDENTICAL` |
| 4 | `tools/check_lost_tour_reruns.py --results experiments/E9_scored_g4/results --logs experiments/E9_scored_g4/scored_logs` | exit 0 |
| 5 | **commit first:** `results`, `scored_logs`, `selfcheck_runs`, and `set_aside` if it is there (all in `experiments/E9_scored_g4`) | the second judge refuses files that are not committed |
| 6 | verdict | `... python -B experiments/E9_scored_g4/verdict.py experiments/E9_scored_g4/results` |
| 7 | recorder off: make the STOP file | |

**Hours:** 49 h for the 30 tours (`INFERENCE`: the real plans times round 4's seconds per step; 20 clean tours 40.7, faults 8.3), plus 4.5 h for the two re-runs; 50 to 55 h by the frozen text. Beside other work more. Memory 2 GB free before each tour, disk 5 GB.

## 4. If it stops

- **The launcher never goes on by itself.** Look at the last line of `scored_logs/start<k>.log` only, not at records. In order: recorder on again; cause from the recorder's file, `dmesg` and the log; commit it on `g4-scored-evidence`; one line in `scored_logs/INTERRUPTIONS.txt`, whose beginning the launcher prints, for example `start1.log 2027-01-05T12:00:00Z: outside | power cut, new boot id in the recorder's file`; then line 2 with `--resume` at the end.
- **outside:** power cut, restart, a kill for memory with our program at most 1.5 GB. Always resumed, within six starts.
- **not shown:** Ctrl-C, closed window, no proof. Once. The second ends the test.
- **inside:** a crash of our own, or above 1.5 GB when ended. The test is NOT PASSED; no resume.
- A wait for memory that failed (6 h) loses no tour; resume.
- `REFUSED` before the first tour uses no start. "recorder is not running": line 1. "tracked changes" or "frozen paths": somebody worked in the folder; find out what, do not reset blindly.
- A re-run that says `DIFFERS`: the run is INVALID. No second attempt.

**Every report of the result states both numbers** (P-303 (2)): arm A's joint 2 up to 120 degrees instead of 116, arm B's wrist up to 565 degrees per second instead of 180.
