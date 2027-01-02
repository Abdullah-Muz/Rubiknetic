# G6's joined state, read by somebody else (2027-01-01)

Read: `g6-integration` at `ddd5bfda`, `G6_STATE_2027-01-01.md` first. The reader is an AI assistant who wrote nothing of G6. UNSCORED. No simulation, no planner, no plan, neither run A nor run B. RAN = tried in a copy of my own, with MuJoCo and the planner blocked; READ = from the text or from git. Branch `g6-integration-review`.

## Verdict

**The joined state is sound.** Nothing was lost, run A counts, four of the five repairs are complete. The fifth was not, and two faults of the same kind lay beside it. The list of questions left out the ones that decide what a pass would mean.

## 1. Faults, all repaired here with tests

| | Found (`FACT`, RAN) | Now |
|---|---|---|
| **R1** | **The comparison with the repeat run ended with an error for every cut recording** (`g6_rerun.npz_content`). Its text says that a cut file is "not comparable"; of 6,310 damaged files 6,133 ended the program instead. No word on the repeat run, and no second try could have been judged | a difference, or "not comparable" |
| **R2** | **The repair of the damaged recording was not complete in the first scorer.** 42 of the 6,310 files got through it (a broken header, an unknown packing, a "locked" entry) and left the whole run without a verdict. The second scorer caught all. The author's test could not show it: its solve had no pose log, so nothing inside the file was read | every kind is caught; the test flies with a pose log and knows six kinds of damage, three of them fail without the change |
| R3 | Bytes that are no text at the end of `STARTS`, `LEDGER` or `BEGUN` ended the verdict. G4's frozen reader does that; the second scorer does not | "INVALID" (`book_lines`) |
| R4 | The names `P`, `N`, `PATH` and nine others were known for the **whole** repository. Today they hide nothing: no test file outside G6 reads one of them. A later switch of G1 to G4 with such a name would not have been noticed (the freeze still fails for every skipped test, so the harm would have been small) | known only in files of G6's two folders, and only as long as no group runs them (`G6_ENV`); one test |

**`_last_pose` (second scorer, reading at the end)** lies on `g6-end-reading` and not here, so it cannot be repaired here. Prepared: `_pose_log` is now the only function of the second scorer that opens a recording, and a test fails as soon as another one does. At the merge:

```
def _last_pose(out: Path, k: tuple):
    """(time, state) of the last reading of the pose log, or None."""
    log = _pose_log(out, k)
    return (log[0][-1], log[1][-1]) if log and log[0] else None
```

RAN with the six kinds of damage: a `ValueError` each time, which both of its callers write down. The first scorer's reading at the end uses `_pose_moments` and is covered by R2.

## 2. The five repairs

Each one taken away, its test run (RAN): **every test fails, and for the right reason.**

| Repair | Without it |
|---|---|
| run A | the hash of `d49_readonly.py`, or of the guard, is not that of run A; a compiler file that names `aim_check` is found |
| torn line | the resumed run writes behind it; the test sees the changed files |
| garbled start line, both kinds of list | G4's `Refusal` ends the verdict |
| damaged recording, first and second scorer | errors of the zip format end the verdict |
| the 12 names | `list` ends with 1 (RAN) |

**Does run A honestly count? Yes.** Worked out from git alone, without G6's own test: of the 49 files on the compiler's list 48 are in `cd592e40` (the commit of run A) and here the same, and have the hash of the list; the 49th, `cube_logic/scramble.py`, is replaced on purpose by `g6_guard_no_generator.py`, the same too. List, guard, its inside, start file and `g6_compile.py`: byte for byte the same. `aim_check` is loaded by `g6_verdict.py` only, which is on no list and which no file of the list imports. Changed since is only the program around it (`g6_compile_one.py`), which does not run inside.
*Small gap, not repaired:* before run B the program asks for the list and the inside (`run_a_problems`), not for the guard itself. Only the test asks for that.

**Lines:** 35 cases (five kinds of damage in four files, with and without the restart rule). All give "INVALID" or, if only the line end is missing, the result; none ends the program any more.

## 3. The joining

| Looked at | Result |
|---|---|
| all merges of G6's branches and of `main` since December, made again by git alone | every one equal to the stored one, but for the one conflict that the page names (one sentence; both facts are kept) |
| twelve branch heads, file by file | no file is missing but `docs/paper` (12 files, taken off the public repository on `main` on purpose) |
| the reviews copied from `g4-decision-audit` | 24 files, all identical |
| left out | `g6-end-reading` 4 commits, `g6-scaling-bench` 2, as the page says. `g6-d61-review` 94 by git's count, 92 on the page |

*To be known:* `run_open_tests.sh` does not run the test programs that lie beside the copied reviews in `docs/`.

## 4. Path and questions

**Times:** compared with their sources (path page, draft section 6.1, G4's text line 897, start sheet of D-3): right, and guesses are called guesses. **Missing was the size of the whole:** 236 to 448 machine hours for the counted solves. It is on the page now.

**The 14 questions** are understandable, and where a "yes" makes passing easier it mostly says so. Two objections were missing (9, 12); added. **Five questions were missing, now A to E on the page.** The one that would surprise most: the simulated cube is never mixed. It starts solved, stickers on a second model show the mixed one, and at the end the cube underneath lies mixed. The program forbids itself the words "solved a scrambled cube"; the page for the user did not say it. Next: one good solve of 30 is enough for the gate's points, while its text names 100 solves.

**Open, as the page says:** the comparison of versions and robot files with G4's practice round (`real_start.prepare`) is missing (READ, right). I would do it before the machine checks.

## 5. Tests

All open test files of G6 (91, and `test_d69.py`) with these repairs, file by file, in a copy without G6's git history: **1,892 passed, 0 failed, 226 skipped, 31 expected failures.** 46 of them are in `test_d69.py`. The other 1,846 are the page's 1,844, 8 new ones, and 6 fewer that were skipped here, probably because my copy has no history. On the first pass four files failed because a new function had moved cited line numbers in `g6_integrity.py`; it stands at the end of that file now, and those four, with the five files that use it most, were run again. `tests/test_freeze_groups.py`, not blocked: 10 passed.
Trial merge with `main` (`a758e829`, `git merge-tree`): no conflict. No frozen, controller or scoring file of G4 is changed.

## 6. Not checked

The planner's tests, the real processes of the cameras, `test_d49_review_v31_code`, everything with MuJoCo. Whether the two long plans can be made. G6's own numbers of chance (section 3 of `G6_AFTER_ROUND4.md`) were read, not worked out again. My repairs have been read by nobody else (now they have: section 7).

## 7. The repairs of this page, read by a third reader (the same evening)

Branch `g6-integration-3`, from `6d5fb9a1`. An AI assistant who wrote none of it. No simulation, no planner.

**Right and complete, but for two missing tests.** Each change was taken away alone and its test run (RAN):

| Taken away | Result |
|---|---|
| R2, first scorer | 4 of 7 cases fail, with the errors that the page names (tokenizer, unknown packing, locked entry) |
| the same catch in the second scorer | 6 of 7 fail |
| R1, repeat run | fails with an error of the zip format |
| R3, lines that are no text | all 3 fail; one fails if only the verdict's own count of starts is taken back |
| **the third catch, in the pose check (`g6_pose_rescore.check_run`)** | **nothing failed.** The change is right; no test held it. One is added (`test_d49_pose_log`): a recording that was *written* damaged, so that its checksum fits |
| **the same lines in the first repeat run's ledger (`g6_rerun.first_rerun_evidence`)** | **nothing failed** in `test_d49_rerun` (40 cases). Right, but held by no test; one is added |
| R4, names known everywhere, or also in a group | `test_the_names_of_g6...` fails each time |

**Damage of other kinds:** 3,872 files of my own (cut, bytes changed, the table at the end and its offsets changed, a piece missing in the middle). The repeat run's comparison never ends. In 52 of them both scorers' readers let an `OSError` ("invalid argument") through on purpose; **both callers catch it** and write the run down as INVALID, so no repair is needed.

**The five questions A to E** are the right ones. A was checked in the programs: it is so (`seq_tour.audit_t0_fields`, G4's rule 5.1, `recolour.recolour_record`). Its text on the state page is written anew, with what the other ways would cost, and with a contradiction between two of our own wordings.

**Closed:** the comparison with G4's practice round (section 4, "Open").

**Tests:** `run_open_tests.sh` from start to end on `2a344731`, in five calls: 94 files, 1,861 passed, 224 skipped, 31 expected failures, **5 failed, all in `test_review_d53_probes`:** its made-up start brought no robot files, and the new comparison refused it, as it should. The stand-in is put right; that file, the executor, the new check and `test_d69` were run again on the repaired state: no failure. Since then only that line and these pages have changed. The two files that ask the planner in every case ran no test, as before. `tests/test_freeze_groups.py`: 9 passed, 1 fails only because MuJoCo was blocked here. **Before a merge the script has to end with 0 once more on exactly that commit,** as the state page asks.
