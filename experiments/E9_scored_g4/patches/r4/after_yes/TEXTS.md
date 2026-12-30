# The patches for the six rules of P-300, and what each one changes

2026-12-30. **The user has said yes to the six rules (P-300, 2026-12-30): `Y2` to `Y6`, `FC4A`, `RW4A`, `RW7`. Applied nowhere; the freeze is not approved.** `Y7` to `Y10` were written after that, because the D-3 author found that text and programs did not do what the user had read; **no second reader has seen them.** `bash ../apply_r4.sh SOURCE TARGET` applies all of them by default. The text of the pre-registration is no longer kept here: `../make_prereg_text.py` makes it (`../PREREG_TEXT_R4_DRAFT.md`), the passages for the user are in `../WORDS_FOR_THE_USER_R4.md`.

| Patch | Changes | Without it |
|---|---|---|
| `Y2` | a drawn plan in which arm A cannot reach a turned place is replaced by the next draw, under its own name (`target_out_of_reach`), and counts towards the 5 % (`scored_list.py`, `fill_scored_trials.py`, `plan_provenance.py`, `verdict.py`, tests). The measuring programs do not change | the fill program stops and says: ask the user |
| `Y3a` | `criteria.py`: a program error in a fault tour fails the tour | the first judge says INVALID, the second NOT PASSED |
| `Y3b` | `criteria.py`: a release whose parting was never seen fails | the first judge passes it, the second fails it |
| `Y3c` | text only | nothing says what a disagreement of the judges means |
| `Y3d` | `tools/verify_g4.py` and what it loads, `tools/verify_g1.py`, join the frozen list: **97 paths**, checksum `a28ef8a63b51f1dd26215cb500287caa94f5df1720a0516050dac3810addda7d` | 95 paths; the second judge could be changed after the scored run |
| `Y6` | `verdict.py --failed-by-rule "..."`: an event for which RW7 says "not passed" makes the verdict NOT PASSED; it can improve nothing | RW7 is text only: `verdict.py` may still print PASS where the text says NOT PASSED |

The tests of the second judge (`tests/test_verify_g4.py`, `tests/test_g4_judges_agree.py`, `tests/test_g4_round4.py`) stay outside the frozen list in `Y3d`: frozen tests must have everything frozen that they load, and `verify_g1.py`'s own loaders cannot be followed by the scan. They run at the freeze in the process REST.

## Y7 to Y10: what the D-3 author found, and what became of it

`FACT`: each point was looked up in the programs, and the new tests fail on the old ones (old verdict program: "PASS" for 2, 3 and 4, "INVALID" for 1).

| # | Found | Now |
|---|---|---|
| 1 | a Python error of ours in a re-run read INVALID, final, even with `--failed-by-rule` | NOT PASSED, final (`Y7`). A re-run with another result, or a folder that does not hold together, stays INVALID |
| 2, 3 | a crash behind the last record, or a second unexplained stop, could read PASS, final; with `--run-stopped abandoned`, too | `verdict.py` reads the start logs and `scored_logs/INTERRUPTIONS.txt` and says NOT PASSED, or INCOMPLETE while a cause is missing. `--run-stopped` is refused if every tour has a record (`Y7`) |
| 4 | a lost tour that was never repeated read PASS, final | INCOMPLETE until the repeat is there and identical (`Y7`) |
| 5 | nothing kept anyone from resuming after a crash of ours | the launcher refuses (`Y8`), and the verdict finds it anyway (`Y7`) |
| 6 | a power cut in the middle of a line ended the run | `Y9`: only what stands behind the last line end is set aside, kept and logged. `run.py` is **not** on the controller list of `tools/post_pilot_check.py`, so round 4 stays the round of record. **Not repaired:** the same in `SELFCHECK_RUNS.txt`, the log of the re-runs |
| 7 | Python errors that end a start counted as "cause not shown" | they are "inside"; launcher and verdict see them in the log. `MemoryError`, `OSError` and Ctrl-C still need a stated cause |
| 8 | "always resumed" against six starts | nothing changed. P-129 set five resumes for **G2** ("at most 5 resumes (runner refuses a 7th start; the verdict gives NOT PASSED if still incomplete)"); P-192 names a "start cap" for G4 without a number; P-281 told the user six starts for round 4. **No row sets six for the scored G4 run.** Written openly into text and page |
| 9 | two causes can fit | "inside" wins, in the text, in the launcher and in the verdict |
| also | after a crash the verdict stayed PROVISIONAL until 33000 and 33001 had been repeated | final by itself (`Y7`) |

`Y3c` was changed with them: the user read that the test passes only if both judges agree. The draft had allowed repairing a judge after the run; both are frozen, so that would have read INVALID anyway. Now nothing is repaired for that run.
`Y10`: the line at 120 hours named an exception that the user had not read.
