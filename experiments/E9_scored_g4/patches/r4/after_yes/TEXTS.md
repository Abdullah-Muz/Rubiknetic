# Patches that wait for the user's yes, and the text of the pre-registration for each

2026-12-30. **PROPOSAL. No answer exists for any of them, nothing is applied.** `YES="Y2 Y3a ..." bash ../apply_r4.sh SOURCE TARGET` tries them. Each can be applied alone. The texts go into `PREREG_REV3_CANDIDATE.md` on its review branch, only after the matching answer; `<row>` is the log row with that answer. The questions in plain words: `../../../FREEZE_READINESS_R4.md`.

| Patch | Changes | Without it |
|---|---|---|
| `Y2` | a drawn plan in which arm A cannot reach a turned place is replaced by the next draw, under its own name (`target_out_of_reach`), and counts towards the 5 % (`scored_list.py`, `fill_scored_trials.py`, `plan_provenance.py`, `verdict.py`, tests). The measuring programs do not change | the fill program stops and says: ask the user |
| `Y3a` | `criteria.py`: a program error in a fault tour fails the tour | the first judge says INVALID, the second NOT PASSED |
| `Y3b` | `criteria.py`: a release whose parting was never seen fails | the first judge passes it, the second fails it |
| `Y3c` | text only | nothing says what a disagreement of the judges means |
| `Y3d` | `tools/verify_g4.py` and what it loads, `tools/verify_g1.py`, join the frozen list: **97 paths**, checksum `a28ef8a63b51f1dd26215cb500287caa94f5df1720a0516050dac3810addda7d` | 95 paths; the second judge could be changed after the scored run |
| `Y6` | `verdict.py --failed-by-rule "..."`: an event for which RW7 says "not passed" makes the verdict NOT PASSED; it can improve nothing | RW7 is text only: `verdict.py` may still print PASS where the text says NOT PASSED |

The tests of the second judge (`tests/test_verify_g4.py`, `tests/test_g4_judges_agree.py`, `tests/test_g4_round4.py`) stay outside the frozen list in `Y3d`: frozen tests must have everything frozen that they load, and `verify_g1.py`'s own loaders cannot be followed by the scan. They run at the freeze in the process REST.

## Texts

**Y2, §3.3 (3), after the sentence on `path_touches`:**
> "The same holds for a compiled plan in which arm A cannot reach a turned target (P-277) within the robot's own tolerance (0.01 mm, 0.001 degrees), found by the same gap check: the tour would break off there with an error. The next draw of the same seed takes its place; the reason is `target_out_of_reach`, counted on its own and towards the 5 % (<row>; decided before any scored plan existed). Every report says how often it happened, 0 included. This raises the chance to pass: such a tour could not have passed."

**Y3a, §5.6, at "INVALID", and §7.3, at "a failing record":**
> "A program error after the first step is a failing record in a clean tour and in a fault tour alike: the run is then NOT PASSED, not INVALID (<row>). Until 2026-12-30 the text of §7.3 and the program disagreed for fault tours, because such a record names no fault to compare with the registered one."

**Y3b, §8, row "A7d", and §5.5, TF5:**
> "A release whose parting of arm A's fingers was never seen has decided nothing; the record is NOT_CHECKABLE and fails (<row>). It was seen in all 83 releases of round 4 and in every release of D45."

**Y3c, §5.6, new last paragraph:**
> "Two programs judge the scored run: `verdict.py` with `criteria.py`, and `tools/verify_g4.py`, written apart from them. The result is PASS only if both say so and agree on every tour: pass or fail, first failing criterion, all failing criteria (`verify_g4.py --compare`, exit 0). If one judge does not pass the run, the result is not PASS. If both pass it but differ in a criterion, the result is held back until the cause is shown from the records. A mistake in a judge may be repaired only by a decision of the user, with the readings of both judges before and after the repair in the report; no tour is flown again for it (<row>)."

**Y3d, §2, list of frozen paths:**
> "The second judge `tools/verify_g4.py` and the write guard it loads from `tools/verify_g1.py` are frozen, too (<row>)."

**Y6, §7.3, rule 4, in place of "the verdict tool may still print PASS; the report states NOT PASSED with this rule, beside the verdict tool's output":**
> "`verdict.py` is then given the event in words (`--failed-by-rule`); it says NOT PASSED and names what the records alone would have given (<row>)."

If `Y6` gets no yes but RW7 does, the old sentence stays, and the report has to say in its first line that the program's PASS does not count.
