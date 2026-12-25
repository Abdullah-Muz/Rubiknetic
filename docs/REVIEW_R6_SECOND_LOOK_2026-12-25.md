# Second look at R6: the repairs, before the rehearsal

2026-12-25. Independent. Subject: `g5-perception-kickoff` at `c698285b` (base `65008682`). First look: `REVIEW_R6_FIRST_LOOK_2026-12-25.md` (`fdb62b15`). DEVELOPMENT; UNSCORED.
Own tests: `docs/review_g5_r6_2026-12-25/test_review_r6_second.py`, 14, all pass (`OPEN`: passes while the gap exists). No MuJoCo, no picture, no verdict that counts; neither launcher started.
**This is not the second reader's word for the start.** That is given after the rehearsal, on the same code.

## Result

**All six points are closed. I would not yet agree to `c698285b`:** three things should change first (N1 to N3), two small ones go along with them (N4, N5). N2 and N3 come from the new automatic end. With these changes and a passed rehearsal I would agree, unless the rehearsal shows something new.

## What must change before the rehearsal

**N1. "Not beside other projects of the user" (P-254) is not guarded.** `FACT`: the gate knows one project by name (`step20_gate.OTHER_PROJECT`). While I tested, a program of another project of the user was running in WSL, and the gate would not have seen it. The page also still says "beside the user's other project only if his row says so", which is about that one project.
Repair, simplest: a line in the run card and in section 6: before the start and after it, look at what runs (`ps`), and start only if nothing of any other project runs. Better: the gate lists every other Python program of the user as "not now".

**N2. Six harmless "not now" close the one approved trial for good.** `FACT`, tested. A "not now" inside a drawing part, and a commit during the run, each use up a start. In version 1 the program stopped at six starts and a person decided. Now it closes the trial, although nothing failed and nothing may have been drawn. The user has allowed one trial.
Repair: "not now" and "a commit was made" do not count towards the six. The two hours remain as the limit.

**N3. An accepted setup can stay unscored although it could be scored.** `FACT`, tested. If starts or hours run out between verdict and score, the trial ends as NOT FINISHED with the sentence "it is not known whether this accepted calibration was good". But verdict, pictures and labels are all there, and nothing has failed. If the setup was bad, this is the most important result of the trial, and nobody looks.
Repair: scoring an existing verdict is not stopped by the limit of starts or hours; the program does it before it closes. The sentence stays for the case in which the scoring itself fails. For that case too the page should say: until it is known, d5 is not used further.

**N4 (small, same place). A missed sign of life ends the watcher.** `FACT`, tested. Exchanging the file can be refused for a moment on a Windows disk, if a virus scan or the search index holds it. It happens about every ten seconds for half an hour. The watcher then ends with an error, and the step runs on alone. No result is damaged, and the next start goes on, but it costs one. Repair: ignore an `OSError` there; and end the step on every unexpected error of the watcher, not only on Ctrl-C.

**N5 (small). `--close` does not see a step that outlived its watcher.** `FACT`, tested. It looks for `step24_` in lines that `live_runners` cuts after 120 letters; with the real paths the word begins just behind the cut. The lock of the launcher covers a living watcher, not this case. A trial closed in that moment could miss a verdict or a score that is written a minute later. Repair: ask for any run of the project whose line holds this folder, or compare before cutting.

## 1. The points of the first look

| Point | State |
|---|---|
| A1 sign of life | **closed;** see N4 for the exchange |
| A2 crash or stop | **closed.** SIGSEGV and SIGABRT are failures; my two tests of the first look no longer pass |
| A3 two checks of R5 | **closed.** Different cameras stop the scoring; the exception is only in the rehearsal's setup 1 |
| B1 every end has an outcome | **closed** |
| B2 verdict without score | **closed** as written; see N3 |
| B3 no valid pictures | **closed.** The author is right about my test: it uses exit 1, a program error. The real verdict program ends with 6, which closes the trial (tested with the real program and a made-up picture problem). Not all faults of a picture file go this way: a wrong order or number of pictures ends with 1, as a program error. That is acceptable |
| small ones | **closed:** rehearsal only with present programs, commit during the run, two hours inside a step, movements not calculated, committed but not opened, comment, R3 and R4 |

## 2. SIGKILL

The sentence is right for the case that matters, and too short.
- **The time limit's own kill** is noted as a failure, also if the step ignores SIGTERM and is ended by SIGKILL (tested).
- **A limit on processor time** would send SIGKILL at its hard value (tested), but no program of the chain and no launcher sets one.
- **Lack of memory:** the kernel's counter is there and is read. It counts every process that was ended, not only ours, so the words "the system had no memory left" are right and "this step was ended for it" would not be.
- **What is missing in the sentence:** a program that eats all memory by a fault of its own gets a SIGKILL from the system. It is then started again, at most six times. Harmless, but say so.

## 3. Closing

- **A better name than the table: no.** I tried all 27 mixes of accepted, refused and accepted-bad with a stop in five places, closed by the program and by hand (135 trials): the name is always that of the table for what exists, and never a pass without three scores.
- **Closing a trial that could go on:** by hand only with a reason, which stands in the result. By the program: N2.
- **Undoing it: no.** Also not with repaired code.
- **Opening results after a stop: no.** Outcome and summary are shown only when the trial is closed.
- If a saved file was changed, it is not used and is named. By that an accepted bad setup could become "not known"; it is visible in the result. Acceptable: guard against mistakes, not intent.

## 4. The author's open points

- **"Not now":** repair (N2).
- **A journal cut at its end by hand:** no repair needed.
- **Two hours on a loaded machine:** no repair needed. Three setups took about 30 minutes by R5's times, and the trial runs alone by the user's word. If the hours do run out, N3 matters.

## 5. P-254 and the page

Nothing in the page is softer than what the user was told. Stricter: d5 is not used any more after an accepted bad setup; invalid pictures get no repair. The row opens the gate for R6 (tested with the real log) and does not allow running beside his project.
To be added: N1; and "changes that the second reader asked for are named in the result" (P-254) should stand in the page as a duty of the report, because the result file does not name them.

## Tests, limits

- Own: 14 passed. My file of the first look: 12 passed, 6 fail because the gaps are closed.
- Author's: `test_perception_step24_rigs.py` 61 passed, `test_perception_no_leaks.py` 46 passed.
- **Not checked:** the rehearsal; everything with MuJoCo; whether the exchange of the file is really refused on this disk (made up in the test).
- For the word after the rehearsal: the commit that I name must contain `results_step24_rehearsal.json`, otherwise the gate refuses.
- No command was refused.
