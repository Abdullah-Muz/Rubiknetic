# PR3: rulings made after launch and before any PR3 record was read (UNSCORED)

Written 2026-12-22T17:44Z. PR3 launched 2026-12-22T17:16:02Z (main `49cac47`) and was still running: `logs/PILOT_DONE` was absent,
and no PR3 record, ledger or start log had been opened for its results by the coordinator or any agent. Source: the
independent review `docs/REVIEW_AFTER_PR3_TOOLS_2026-12-22.md` (`516f786`), findings 1 and 3 and section 3.
Basis: the user's standing approval (P-214). To be copied into the decision log after PR3 ends, because `main` is not
changed while the pilot runs. The commit time of this file is the authoritative time.

**Fixed files.** `PR3_PRESTATED_READINGS.md` and `check_pr3_readings.py` (SHA-256 `dc57851b...`) do not change. The
checker's output is reported as it is, with the ruling beside it wherever the two differ. These rulings were made after
launch, so every report says so. Each one takes the stricter or less conclusive option.

## Verdict rulings

| # | Question | Ruling |
|---|---|---|
| V1 (finding 1) | Can PR3 read PASS if the independent re-judge disagrees or did not run? | No. PASS and FAIL both need the re-judge status AGREE; otherwise the reading is UNDECIDABLE and goes to the user. |
| V2 (finding 3) | Can PR3 pass after an unplanned interruption and a manual resume? | No. This is P-212 (2) as approved ("one resume"; a kill-and-resume check FAIL fails PR3) and the check as committed before launch; nothing is loosened. The user is told this before choosing a manual resume or abandonment. A pause without a process exit (for example the laptop sleeping) is not a start and does not count. |
| V3 (finding 6) | What is a complete PR3? | Exactly the ten trials s28163-s28172, all c1, once each. Any other set is UNDECIDABLE. |
| V4 (finding 7) | Which commit? | The run commit in the manifest must equal `HEAD_at_launch.txt`; otherwise UNDECIDABLE. |

## Rulings on the pre-stated readings

| # | Point | Ruling |
|---|---|---|
| R1 | One turn over both the core and the drift limit | One event per turn, read by its F2 label (a drift failure with core rotation >= 1.5 deg is read by F2 too). NONE is not explained. |
| R2 | The only event is a FLAG_MISMATCH | The set reads NO_FAILURE_EVENT, and the mismatch is checked by hand and reported. |
| R3 | A failure on the second closing attempt | misB_z is taken from the failing attempt's own H1 pose. Both values are reported. |
| R4 | A non-finite aperture on a first closure | P1 is UNDECIDABLE. |
| R5 | A failing tour with no F1 event | F6 is always quoted with the list of such tours. If there is one, the set is at most PARTLY_EXPLAINED. |
| R6 | P1-P7 when a record is missing or F6 is NOT_DECIDABLE | Provisional; never quoted as HELD. |
| R7 | Labels that are not in the text (UNSCORABLE, DRIFT_UNSCORABLE, A2_UNKNOWN, A2_WIDE_UNKNOWN_POSE, A2_IN_BAND; DRIFT_WITHOUT_CORE from a NaN core value) | "Not decidable". Never read as a new mechanism. |

## Addendum: points raised while implementing the rulings

Written 2026-12-22T18:13Z, still before any PR3 record was read (`logs/PILOT_DONE` absent). Source:
`docs/RESPONSE_REVIEW_AFTER_PR3_TOOLS_2026-12-22.md`, "Points reported, not changed". The rulings above keep their text.

| # | Point | Ruling |
|---|---|---|
| A1 (R3) | Both closing attempts fail A2 | The first failing A2 decision decides, as F4 already says, with that decision's own H1 pose. The second attempt's values are reported beside it. |
| A2 (R4) | A first-closure aperture that is absent (null) | Treated as non-finite: P1 is UNDECIDABLE. |
| A3 (R5 with R2) | A failing tour with no failure event, or with only a FLAG_MISMATCH | R5 comes before R2: a set with such a tour and no other event reads NOT_EXPLAINED_BY_PR2_MECHANISMS. NO_FAILURE_EVENT is used only when no tour fails. |
| A4 (R7) | One event that is not decidable | The set reads NOT_DECIDABLE_FROM_RECORDS; the decidable events are still listed with their own readings. |
| A5 (V1) | An INCOMPLETE run whose records the re-judge cannot process | UNDECIDABLE, and it goes to the user. It is never read as PASS or FAIL. |

## Addendum 2: verdict rulings from the second review

Written 2026-12-22T18:44Z, still before any PR3 record was read (`logs/PILOT_DONE` absent). Source:
`docs/REVIEW2_AFTER_PR3_TOOLS_2026-12-22.md` (`960fc48`).

| # | Question | Ruling |
|---|---|---|
| V5 | May a run that was declared ended without `PILOT_DONE` read PASS? | No. If its records would otherwise read PASS, the reading is UNDECIDABLE and goes to the user. A FAIL or INCOMPLETE stays as read. The check file states that `PILOT_DONE` was absent and names the decision row. |
| V6 | A kill-and-resume check that is PENDING (for example a start log without its exit line) | Not a FAIL and not a PASS: UNDECIDABLE, and it goes to the user with the missing line named. P-212 (2) fails PR3 on a check that reads FAIL, and that is unchanged. |

## Addendum 3: a failing tour with a pending check

Written 2026-12-22T19:10Z, still before any PR3 record was read (`logs/PILOT_DONE` absent). Source: the author's report on `eca0aca`.

| # | Question | Ruling |
|---|---|---|
| V7 | Run state COMPLETE, the re-judge AGREE, at least one tour fails, and the kill-and-resume check is PENDING | FAIL. P-212 (2) requires every tour to pass, so the pending check cannot change the outcome. The pending lines are still named. V6 applies only when the pending check is the only thing left to decide. |
