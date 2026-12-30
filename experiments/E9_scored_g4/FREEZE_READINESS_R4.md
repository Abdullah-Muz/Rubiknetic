# Is G4 ready to be frozen? (after practice round 4)

2026-12-30, branch `g4-freeze-r4`, checked on `main` `c1bdcc58`. **Prepared only. The freeze is not approved, nothing is applied to any branch, no second reader has seen this.** Details: `patches/APPLY_ORDER_R4.md` (patches, frozen list, tests) and `patches/r4/FILL_LIST_R4.md` (numbers and texts).

## In short

**Not ready: the programs are close, the text and seven questions are not.** The freeze patches fit today's `main` again and pass their tests in a copy. Missing are a second reader, the text of the pre-registration, the scored plans, and the user's answers below.

## Ready (`FACT`, tried from an empty copy; unread)

- **All patches in one order, with one script.** Ten patches were made again (04, 05, 06, 09, A1 to A3, B2, B3, B5); a B4 is there in case D-3's new kit is not merged first; three are new. Content carried over; what is new in it is named in the apply order.
- **The gap check measures what the robot flies.** At every receive before a half turn it takes arm A's turned target, with the robot's own `aim.py`, and all paths after it. Compared with round 4's committed gaps: one whole plan (107 paths that both have) identical, one further receive equal within 0.002 mm. A result without the angle, with other numbers or with an angle that is not the plan's own is refused at every scored start.
- **The frozen list has 95 paths**, worked out by the coverage scan; nothing that the scored path loads is missing.
- **No verdict of the 36 recorded tours changes**, and both judges agree on all of them.
- **Round 4 stays valid:** the freeze changes no file that moves the robot.

## Missing

| What | Who or what it waits for |
|---|---|
| Second reader for everything above | first; the tool refuses to apply the four remade series patches until then |
| **The two judges differ in four cases** (section below) | being checked by a second reader; to be settled **before** the freeze, because it freezes one of the two judges |
| New checksum of the gap programs (`1122d84e...`) in the log, with the reason (P-278) | a reader's yes; then `GAP_PROGRAMS` gets its row number |
| All 28 development plans and round 4's ten measured again: without the angle (must equal the old values) and with it | about 25 minutes of geometry; not done, only one plan and one receive were tried |
| The text of the pre-registration, read until accepted | the answers below; `FILL_LIST_R4.md` |
| The 30 scored plans, their gaps, the scored list | the user's yes; about 6 hours (`INFERENCE`: 751 s per plan in round 4) |
| Seed search, repeated and recorded | right before the freeze |
| The freeze tests themselves | about 3 hours, real simulations |

## Where the two judges differ

Reported by the D-3 preparation (`480ad729`). Nothing was changed here. `verify_g4.py` is not frozen, `criteria.py` is.

| Case | `criteria.py`, `verdict.py` | `verify_g4.py` | Checked here |
|---|---|---|---|
| **(a) a program error in any tour** | the run is NOT PASSED | the whole run is INVALID | not checked |
| (b) TF3, TF4: the turn arrives as asked, but more than 2 degrees off | passes | fails | yes, read in the code |
| (c) TF5: arm A's parting never seen, then the watch stops | passes | fails | not checked |
| (d) TF1 with a bad turn before the fault | fails | fails, names one criterion more, so the comparison says DISAGREE | yes, read in the code |

(a) matters most, because it can hit any of the 30 tours.

## What the user must decide, in this order

Nothing here is decided. Each has a recommendation (`PROPOSAL`).

1. **The words of the claim.** P-282 promises that these are shown again before the freeze: the short scope phrase, the paragraph for the pre-registration, the list of changed decisions (`CLAIM_ROUND4.md`). New since then: the sentence on TF5 (P-295), "the check needs the watch" (P-294), and the wording that **D-3 flies after the freeze** (`FILL_LIST_R4.md`, part 5). *Recommended: as drafted.*
2. **A drawn tour in which arm A cannot reach a turned place: replace it by the next draw, as for a touching plan, and count it towards the same 5 %?** P-278 does not name this case; the programs now stop and ask. It did not happen in round 4 (27 of 27 reached). *Recommended: yes; such a tour would certainly break off, and a program decides. It must be answered before the scored plans are made; then three programs change once more.*
3. **How the judges' four differences are settled,** above all (a). *Recommended: NOT PASSED for a program error; the rest after the second reader's report.*
4. **What happens if a planned-fault tour (D-3) fails after the freeze?** No rule exists. *Recommended: the scored run does not start, no tour is flown again, the cause is worked out, then the user chooses. A repair of the robot's program would need a new practice round and a new freeze.* The user should know the price of the order freeze, then D-3: the scored plans would then exist already.
5. **At 120 hours of computing: go on and report, instead of stopping?** Today's rule stops (P-187 #18 a), and a stopped run without a failure then counts as NOT PASSED for good (approved in P-202 (2), to be confirmed). `INFERENCE`: about 60 hours are expected. *Recommended: go on and report.*
6. **Rules for an interrupted scored run** (`RW7`): an interruption from outside is always resumed; one crash of our own program ends the run as NOT PASSED; two whose cause cannot be shown end it, too; a lost tour is flown again afterwards. *Recommended: yes. It is stricter than today.*
7. **The freeze itself,** together with making the 30 scored plans. *Only after 1 to 6 and the second reader.*

To be told, no question: the freeze tests run as five processes instead of four (P-187 #16 a); the drop check's limits stay as they are.

## Order of work

1. Second reader: this branch and the judges' differences. 2. Questions 1 to 6. 3. Merge the branches and tools (steps 1 and 2 of the apply order), D-3's new kit with them. 4. Log row for the gap programs, all development plans measured again. 5. Step 3; with the user's yes the scored plans, gaps, list. 6. Text on its review branch. 7. Freeze commit, freeze tests. 8. D-3. 9. Question of its own: the scored run.
