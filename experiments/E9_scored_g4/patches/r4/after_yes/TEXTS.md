# The patches for the six rules of P-300, and what each one changes

2026-12-30. **The user has said yes to the six rules (P-300, 2026-12-30): `Y2` to `Y6`, `FC4A`, `RW4A`, `RW7`. Applied nowhere; the freeze is not approved.** `Y7` to `Y11` were written after that, because text and programs did not do what the user had read; **read twice; the last repairs taken over exactly as the reader gave them.** `bash ../apply_r4.sh SOURCE TARGET` applies all of them by default. The text of the pre-registration is no longer kept here: `../make_prereg_text.py` makes it (`../PREREG_TEXT_R4_DRAFT.md`), the passages for the user are in `../WORDS_FOR_THE_USER_R4.md`.

| Patch | Changes | Without it |
|---|---|---|
| `Y2` | a drawn plan in which arm A cannot reach a turned place is replaced by the next draw, under its own name (`target_out_of_reach`), and counts towards the 5 % (`scored_list.py`, `fill_scored_trials.py`, `plan_provenance.py`, `verdict.py`, tests). The measuring programs do not change | the fill program stops and says: ask the user |
| `Y3a` | `criteria.py`: a program error in a fault tour fails the tour | the first judge says INVALID, the second NOT PASSED |
| `Y3b` | `criteria.py`: a release whose parting was never seen fails | the first judge passes it, the second fails it |
| `Y3c` | text only | nothing says what a disagreement of the judges means |
| `Y3d` | `tools/verify_g4.py` and what it loads, `tools/verify_g1.py`, join the frozen list: **97 paths**, checksum `a28ef8a63b51f1dd26215cb500287caa94f5df1720a0516050dac3810addda7d` | 95 paths; the second judge could be changed after the scored run |
| `Y6` | `verdict.py --failed-by-rule "..."`: an event for which RW7 says "not passed" makes the verdict NOT PASSED; it can improve nothing | RW7 is text only: `verdict.py` may still print PASS where the text says NOT PASSED |

The tests of the second judge (`tests/test_verify_g4.py`, `tests/test_g4_judges_agree.py`, `tests/test_g4_round4.py`) stay outside the frozen list in `Y3d`: frozen tests must have everything frozen that they load, and `verify_g1.py`'s own loaders cannot be followed by the scan. They run at the freeze in the process REST.

## Y7 to Y11: PASS must be proven

First version: after the D-3 author had found nine places where text and programs did not do what the user had read. First reading: "must change first" (`../REVIEW_R4.md`, R1 to R11). Second reading, of the second version: "must change first, three small repairs" (S1 to S3, same page); this is the third version, with his lines taken over as they stand (`../review_rule6/second_reading_repairs.diff`). `FACT`: the reader's five attack scripts (`../review_rule6/`) run unchanged on the new state; their cases are now tests of their own. (Four of the old attacks, the real runner's line in A2, B2, K0 and K1, take the second line of the log, which is the start line since the launcher writes a first line; `test_the_real_runner_writes_these_lines` takes the right one.)

**The rule of the new `Y7`.** The verdict program starts from "not passed yet". It says PASS only if every start log, every line of `STARTS.txt` and every re-run is known to have ended well or has its cause written down, every lost tour was repeated identically, and the second judge agrees. What is unknown is INCOMPLETE, never PASS and never silently NOT PASSED.

| Reader's point | Now |
|---|---|
| R1, R2, R4: a segfault or an error of our own, called "outside" by whoever wrote the line | the log wins: a signal of our own program (exit 132 to 136, 139, 159) or a Python error that only our code raises is NOT PASSED, final |
| R3: a start that died before its line in `STARTS.txt` | every log counts by itself; no log, or a log without its last line, needs a cause. `HEAD_at_launch.txt` shows a log that is gone |
| R5: an old line covers a new start | the line names the log **and the launch time** (`start2.log 2027-01-31T12:00:00Z: outside \| why`). The launcher never uses a number twice and writes number, time and boot id into the log first (`Y8`) |
| R6, R7: short memory or a full disk read as our fault, by the name of the error | names that can be either (every `MemoryError`, `OSError` and its kinds, a broken worker, Ctrl-C) decide nothing: they need the written cause. After three failed attempts to load a tour the errors of the attempts are looked at |
| R8: our own crash with a cut ledger line read INVALID | NOT PASSED. An end by our own program comes before INVALID, whose causes stay listed. Without such an end a torn last line keeps INVALID from being final: "resume once" |
| R9: a missing line end threw a whole line away | the line gets its line end and counts; only a torn piece is cut (`Y9`). A second power cut loses no trace, and the verdict names what was set aside |
| R10: PASS without the second judge | `verdict.py` starts `tools/verify_g4.py --compare` itself, on the same files and against its own judgements, and writes the checksums of both programs and the record lists into the report. No result: no verdict yet. Another word or one tour judged differently: NOT PASSED |
| R11: a power cut while a re-run is logged; the leftovers of the 120 hours | `Y11` mends the log before the next attempt; a finished result is never drawn again. An attempt that ends with a Python error leaves it in the log. `compute_cap` is gone as a way to stop (`Y7`), and the exception in the candidate and in the runbook (`Y10`) |
| Second reading, S1: an error of ours in a re-run **after** the tour, while the arrays are compared, was not in the log | it is (`Y11`): NOT PASSED whatever is written |
| S2: an error that Python ignores while closing down, and the last words of a half-started worker, were taken for the end of the start | the first does not count, the second decides nothing (`Y7`) |
| S3: a power cut ends the recorder too, and nobody asked for it | the launcher refuses every start while it does not run (`Y8`). A re-run has no launcher; there nobody asks |
| N1, N5: a log that lost its end could stand for another start; a file of causes with a byte order mark could not be read | `run.py` writes number and time of its launch into its line of `STARTS.txt` (`Y9`), the verdict pairs by them; the mark is skipped (`Y7`) |
| R12, six starts | not touched: questions for the user |

**`Y11` also** repairs what the text had wrongly said of `selfcheck.py`: it now pins the threads to 1 and refuses `python -O`, as `run.py` does. The tool is in the frozen list and not on the controller list; it moves no robot.
**One reading for two programs:** the launcher asks `verdict.py --may-resume`; the rules stand in one place only.
**What the operator still decides:** the word "outside" or "not shown" for ends whose log proves nothing (exit 137, a broken worker, no last line). A second reader checks the evidence.
**The reader's other wishes, not taken over:** a bus error (exit 135) and "can't start new thread" still count as our own; an error in a thread that did not end the run is not named in the report; if the second judge cannot be started at all, `verdict.py` ends with a traceback and keeps no report (no PASS); between power cut and resume it can read INVALID, not final.
**Could be left out to make it shorter** (`PROPOSAL`, about 60 lines): the mending of the re-run log (`Y11`) could be a refusal with a manual instruction; the list of the errors of three failed attempts could always ask for a cause. Kept, because P-300 says "always resumed".
**Not changed:** `criteria.py`, `verify_g4.py`, `integrity.py`, `aim_check.py`. All 36 recorded tours: same words, same failures, checksum `aa54ab1a2bda6ad4` with old and new programs.
