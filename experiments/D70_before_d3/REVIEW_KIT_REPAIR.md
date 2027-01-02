# Second reading of the repaired D-3 kit (2027-01-01)

Read: `g4-before-d3` at `b657c4ae`, difference to the freeze `caa08d32`; folders `E9_scored_g4/fault_smoke_d3` (not frozen) and `D70_before_d3`. The reader is an AI assistant and wrote neither. **No simulation, no planner, no real launcher; nobody was asked anything; no frozen file, no row of the log and not `approval.py` was changed.** RAN = tried by me, READ = from the text.

## Verdict

**Ready, with the small repairs below (on this branch only), after step 13's row and the user's yes.** Two things must be seen to before the row is written:

1. **This version of the kit is on `main` before the row** (as the first repair already asked).
2. **The gate table below the decisions ends the approval, too** (K1). Its line on G4 is out of date and somebody is likely to bring it up to date now.

## Findings

| # | Weight | Finding | How known | Done |
|---|---|---|---|---|
| **K1** | **can lock D-3** | `approval.py` takes every later *line* of the log, and the gate table stands behind every row. A new line on G4 that says "planned-fault", "practice tours", D-3 or `caa08d3` refuses the start, **even if it was written before the start row**. "practice round 4" and "frozen (P-312)" are harmless | RAN on the real log | said in run card and start sheet; test |
| **K2** | wrong end possible | `D3_SILENT_S` was not looked at. `2h` ended a healthy compiler after two looks (two minutes), `0` or `abc` at the first look; a number below 1621 could have ended the slowest plan so far | RAN with a made-up compiler | whole seconds, 3600 or more, refused before anything else; seven cases tested |
| **K3** | could hang | The limit sent TERM once. A compiler that does not listen to it went on for ever, and the watcher was gone. The real one has no such handler (READ), so unlikely | RAN | KILL after 10 more seconds; test with a deaf stand-in |
| K4 | minor | If the compiler ended well in the very moment of the limit, five good plans were called "no sign" | READ | the limit counts only if the compiler did not end with 0 |
| K5 | minor | `reading.py`: a "closed" line without its number broke off the whole reading, although that line is only told. `starts.py` always writes the number (READ), so only a damaged file could do it | RAN | "start ?"; test |
| K6 | the question | What a user would want to know and the question does not say: section "The question" | READ | list in the start sheet, to be said beside it; question and row unchanged |

Left as they are:
- If one plan breaks off with an error of our own **and** another one really fails its check, the message is "No plan is at fault". After the second making the real failure comes back and is then named.
- After a normal end the watcher's last `sleep` lives on for up to a minute. It holds no file of the run and no check looks for it.
- If the launcher itself is killed hard, compiler and `tee` live on, as before the repair; the watcher ends at its next look.
- The lines under "A torn line" would also cut off a last line that is whole and lacks only its line end. The run card allows them only after the `JSONDecodeError`.

## The four questions

**1. The watcher.** RAN with `limited()` cut out of the script, and with the whole script and made-up compilers, in clones with a path of 11 and of more than 140 characters:

| Can it ... | Answer |
|---|---|
| end a healthy compiler? | not with the limit as delivered (a sign every 8 to 27 minutes, limit 60); with a wrong `D3_SILENT_S` yes: K2 |
| kill a process that is not ours? | no. It goes by the tag of this one start; a made-up process with another tag lived |
| hang, or leave something? | K3; otherwise nothing was left but the short `sleep` |
| swallow Ctrl-C? | no: it reached the compiler, the end was "An interrupted run", not "no sign" |
| misread a laptop that slept? | no: the whole family was stopped for longer than the limit and woken; it counts looks, not time |
| exit codes and messages | 0 good; 2 refused, half-made set, gate; 3 silent, own error; Ctrl-C neither 0 nor 3. The line that it prints for the way on works |

**2. The reading.** `reading()` and the exit codes are word for word as before (READ); only lines are added. Missing and empty `starts.jsonl`, a start without a tour, a tour that is not in the list: fine (RAN). A torn `starts.jsonl` breaks off as before, in `causes()`, before anything is printed. K5 was the one new way to lose a reading.

**3. Run card and start sheet.** Followed line by line without starting anything. Paths, variables, branch names, order and the freeze commit (40 digits) are right; the row of the sheet is the draft with the commit filled in, and its question is the one of the draft (a test compares them now). The files named under "After the plans" are those that the script prints. The folders `Rubiknetic_d3_run` and `g4_d3_evidence` and the branch `g4-d3-run` do not exist yet: right. The scripts in the main folder have Linux line ends.
Real log, a made-up row P-313 for step 13 that names `caa08d32` behind P-312, the draft row P-314 with a made-up answer behind P-15: **accepted**, also with Windows line ends. Behind P-312: refused. Step 13's row behind the start row: refused. "Yes", "Ok", "Yes, go ahead", "Yes please": accepted; "sure": refused.

**4. The question.** It is honest about time, purpose, gaps, repeats and what follows a failure. Not in it, and now listed in the start sheet to be said beside it: no such tour has flown with today's robot, and by twist alone one of five fails with 5 to 10 % (`INFERENCE` of the readings page); a failure can end in a new practice round and a new freeze; the seeds were flown before; a plan that cannot be made also comes back to the user; a crash of our own is told but does not fail a tour (question 8, open); the yes settles questions 2, 3 and 7; two windows, internet at every start, and everything goes to the public repository.

## Tests

RAN in a Linux clone of my own, deleted afterwards: the kit 73 (65 before), this folder 7 (5 before): **80 passed, none failed, none skipped.** The whole way with the made-up compiler also in a clone with a path of more than 140 characters. On the kit as it was, 8 of these fail: five of the seven limits, the deaf compiler (inside `test_whole_way_the_plans`), the line without a number, the gate table. `test_the_row_of_the_start_sheet_is_the_draft_with_the_freeze_commit` is a guard: it passed before, too. `tools/test_run_logged.py` was not run again; `tools/run_logged.sh` is unchanged.

## Not checked

The real compiler, planner, recorder and launcher; a real laptop sleep; `make_clone.sh` against GitHub; part B of the start sheet (the scored run). Step 13 had no row when this was written.
