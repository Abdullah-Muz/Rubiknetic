# The second reading of the freeze preparation after round 4

2026-12-30. **All readings were made by a model, not by a person and not by the user. They approve nothing**; every yes in `../../FREEZE_READINESS_R4.md` is still open. The reader worked in copies of his own and did not write any of the files he read; his findings reached the author through the coordinator, and this page sums them up from there.

| Reading | State | Result |
|---|---|---|
| first | `312ca64a` | **"must change first"**, points 1 to 9; three more came with it from the coordinator (10 to 12) |
| closing check | `4a48b8a5` | **"may be merged as preparation"; the gap programs "may be pinned as they are"** (`ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961`); eight last points |
| final read | `e8182cae` | **"may be merged as preparation"**, after four small points |

## First reading: found, and what became of it

| # | Finding | Repair (state of the closing check) |
|---|---|---|
| 1 | two tests fail as soon as the scored list and the gap result exist, one of them frozen | `A1R4`, `A2R4`; trials run with stand-ins for both |
| 2 | the freeze tests' process REST could never reach "0 failed, 0 skipped" | `B5R4`, six processes |
| 3 | after an aimed receive cube and arm B stand up to 3 mm beside the plan; the gap programs moved arm A only | repaired and measured against round 4's records |
| 4, 5, 6 | the fill list was too kind about what raises the chance to pass; missed eleven commits and several places | rewritten; the commit list now comes from git (`frozen_commits.py`) |
| 7 | the rule for the scored list let a NaN and a missing path through | `A1R4`, `C1R4`; exit 0 of `plan_provenance.py` is a condition |
| 8 | the first scored start took any MuJoCo version and robot model | `E1R4` |
| 9 | no procedure for round 4, no way back described | `FREEZE_PROCEDURE_R4.md` |
| 10 to 12 | the second judge's repair, and what waits for the user | `after_yes/` |

## Closing check: eight last points

All worked in after `4a48b8a5`; **read once more at `e8182cae`, see below.** 1 the way back would have deleted the 30 plans; 2 missing steps and commands in the procedure, and this page; 3 six tests of D-3's kit could not run on frozen code; 4 the questions to the user understated objections; 5 a no to questions 5 and 6 could not be tried; 6 two more places in the text that put D-3 before the freeze; 7 D-3 measured its gaps with old programs; 8 the 28 development plans measured by the reader, now on record.

No patch file and no gap program has changed since the closing check (`SHA256SUMS` and the checksum above are the same). Changed were `apply_r4.sh` (switches for a no), D-3's kit, pages and results.

## Final read: four small points

1 `ready.py` took a gap file of other programs or of an older freeze, and `gaps_aimed.py` a result from another scene, with other shapes, with unknown words or with paths "of no trial" that touch: all refused now, each with a test. 2 the way back when a commit fails after `git add`. 3 a wrong reason for committing the plans early. 4 where the report of the seed search lies. Worked in after `e8182cae`; **these last changes nobody has read.**

## The four remade patches

`tools/apply_freeze_patches.sh` refuses them until a commit empties its list `AWAITING_REVIEW_REAL` and names a review. This is that review; it holds for exactly these files:

| Patch | SHA-256 |
|---|---|
| `04R4_reason_mapping_A_criteria.patch` | `54936f9ef22dd2bd013728f4982fd9a69182c2468f2bb0f63126daecc135ca08` |
| `05R4_reason_mapping_B_section_order.patch` | `458b949c73c0435c55095875289f0a2ff14b6f164f9b6de0d8b9bd8586743a0d` |
| `06R4_reason_mapping_C_verify_g4.patch` | `42e185a7a57f703f7451b03f9c5de8ff8a478f4c4b101d28cec94489d2115ea6` |
| `09R4_reason_mapping_D.patch` | `393637b97f8e4dd9d038673c7e6b866d1a252c71cadded8c0c73000a991ee5a1` |
