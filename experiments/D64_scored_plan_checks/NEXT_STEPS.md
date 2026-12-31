# D64: what may go to `main` now, and what must wait

> **Out of date since 2026-12-30.** Round 4 has passed and the user has put the freeze before D-3 (P-290), so "A1 to A4 only after D-3" no longer holds. What is applied, when and in which version: `experiments/E9_scored_g4/patches/APPLY_ORDER_R4.md`. The draft of the log line for B5 below still stands.

2026-12-27, `main` at `219a4479`. A list for whoever merges; nothing has been merged from here.

## Now

| What | Why it is safe (`FACT`, tried in a clone) |
|---|---|
| **The branch `g4-plan-gap-check`** | merges without conflict and adds files only in `experiments/D64_scored_plan_checks/`. The patch drafts lie there as text and change nothing |
| **together with patch A0** (`tools/freeze_groups.py`, one line) | without it `tests/test_freeze_groups.py` fails on `main`; with it, it passes. The file stands in no frozen list and not on the list of controller paths |

Both touch no path of the round 3 controller and no frozen file. Round 4 brings the same three measuring programs, byte for byte: its later merge has no conflict with this one. **After the merge the three programs must not be changed** (checksum `b8df50c1...`, P-274).

With D64 on `main`, correction 1 of `TEXT_CORRECTIONS_PROPOSAL.md` loses its obstacle; it still waits for the freeze commit, as 14 does.

## Not before round 4 has ended

| What | Why |
|---|---|
| **A1, A3, A4** | they change files in G4's list of frozen paths (`scored_list.py`, `plan_provenance.py`, `verdict.py`, three tests). Round 4 changes `verdict.py` and `test_g4_verdict.py` too, and the D-3 start check refuses a changed frozen file |
| **A2** | needs A1 and the branch `g4-freeze-r3` |
| **after that** | D-3 fault tours and D45 first, then A1 to A4, before the scored plans are compiled |
| **B1 to B5** | only in the freeze commit, in place of FC2, FC3 and P16. B5 also needs its line in the log (below) |
| the other branches of the order in `patch_drafts/README.md` | not part of D64; the order is the user's |

**If round 4 passes:** first the list in `patch_drafts/ROUND4_CHANGES.md` (new measuring programs that know the angle, new checksum, B2 to B4 again, freeze patches 04 and 06 again) and the user's answer about a turned target that arm A cannot reach. **If it fails:** the drafts are used as they are.

## Draft of the log line for B5

Not entered; number, date and status are for whoever keeps the log. P-187 #16 a and P-188 (T-split) were decisions of the user, so the user should at least be told.

> | P-NNN | **G4 freeze: the freeze tests run as five processes instead of four (changes P-187 #16 a and P-188 T-split; procedure, no simulation).** So far: G1, G2, G3 and the rest. New is a fifth process, PLANS: `experiments/D64_scored_plan_checks/test_d64_plan_checks.py` and `experiments/E9_scored_g4/test_fill_scored_trials.py`. Reason: these are the tests of the programs that measure and pick the scored plans (P-278); until now they were not run at the freeze, because they lie outside `tests/`. They need a process of their own, because the gap check loads the planner's files under short names, which would disturb other tests. "0 failed, 0 skipped in every group" is unchanged. Patch draft B5 on `g4-plan-gap-check`, agreed by a second reader (`2f6d9c0c` on `g4-deep-rca`); applied only in the freeze commit | <status> |
