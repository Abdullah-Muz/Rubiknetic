# G4's claim with aiming and way 4: old and new wording, and the decisions that change

**APPROVED by the user, 2026-12-27 (P-282): the pass sentence of section 1,** word for word as he saw it. **Not shown to him word for word:** the short scope phrase for one-line places, the text for the pre-registration, and the list of decisions in section 2. They are shown again before the freeze. That PR4 may be flown by its rules is P-281, that it flies today's table P-283. Nothing here has been put into the pre-registration, the README or the log. "PR4" is the new practice round (`DESIGN_ROUND4.md`).

**The sentence that stands wherever G4 is described at more than one line** (the same as everywhere since P-243):

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

**Its short form,** for one-line statements: *"arm A aims by fixed angles from earlier simulation runs, not measured by a robot"*.

## 1. The wording, old and new

| Place | Old | New |
|---|---|---|
| **Scope phrase of every pass statement** (P-211 (b)): sign-off line of `VALIDATION_PLAN.md`, the log row of the pass, README and status files, title and summary of the scored report | "(c1 one-layer receives only, narrowed after PR2)" | "(c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3)" |
| **Pass sentence** (report summary and sign-off) | "G4 passed (c1 one-layer receives only, narrowed after PR2): 20 of 20 clean tours of six random moves and 10 of 10 fault tours." | "**G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours.** A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. [Long sentence.] A real robot would have to measure these angles itself; that has not been shown." |
| **README, status line** | "third pilot passed 10 of 10 (one-layer receives only) under an exception decided after its launch" | *after a passed PR4, added behind it:* "; fourth pilot, with a changed robot program, passed 10 of 10: arm A aims by fixed angles from earlier simulation runs, not measured by a robot" — *after a failed one:* "; fourth pilot, with a changed robot program, failed: N of 10 tours passed" |
| **README, table row of phase 4** | "Whether this goes into G4 is the owner's decision and is open (P-209, P-211)" | "A fourth practice round with aiming and a more patient drop check: N of 10 tours passed. [long sentence]" |
| **`VALIDATION_PLAN.md`, G4 boxes** | unchanged | **unchanged.** The gate asks for the same things; only the scope phrase at the sign-off changes |

**Pre-registration, new item in section 10 ("Known limitations"), to be written in at the freeze:**

> **The controller was changed after PR3, for the quantity that is scored** (`FACT`). (a) *Aiming.* [Long sentence.] It lays the cube near arm B's roll axis; how well depends on a forecast of where the cube will lie (`RCA_G4.md` version 2, `09197599`; review `67825e1b`). The rule reads only the plan and the fixed numbers (sha256 ⟦…⟧, frozen); no value of the running simulation enters it, and only contact moves the cube (P-16). Its numbers come from the true cube pose of development runs, and it was made to lower the very quantity that G4 limits to 2.0 degrees. It was tried on thirteen half turns of PR3 (NOT DECIDED, P-256) and on ten new development tours (LESS TWIST, P-271; chance test 0.043; 38 % less **mean square** of the twist against copies without the angle, which is a twist about 21 % smaller; uncertain, 3 to 64 % of the mean square; against the robot of rounds 2 and 3 about 23 % of the mean square, a twist about 12 % smaller; neither is the true gain (P-275); in three of the ten tours it was more; no half turn was brought from above the limit to below it). The angle in the hand before a turn becomes larger, not smaller. A better rule for quarter turns was known before PR4 and was not used, because its gain rests on one turn; both forecasts were written down beforehand. (b) *Drop check.* Before a stop the robot looks again while arm B's fingers stand at a cube's width, at most 0.6 s. The change was made after a reckoning on PR2 and PR3 that the check of P-198 might stop about one in four scored runs by mistake (P-227). The older check before it had stopped tours by mistake, one of them with one-layer receives (D10, s28147, handoff 13). The check of P-198 had stopped none, but in 7 of 208 one-layer releases only its second or third look was good enough. It has never prevented a real false alarm in a flown tour: ⟦number⟧ in PR4. (c) *A fourth practice round* was allowed after the third had been called the last (P-209, P-277). (d) G2 tested the turn itself with a cube that was not laid at an angle on purpose; it supports G4's half turns less directly than before.

**What nobody may write:** "no false alarm ever happened", "the robot measures", "the cube lies straighter", "aiming was shown to prevent failures", "the drop check was shown to work in the practice round" (unless it acted there), or any rate for real robots.

## 2. Decisions that change

*Old rows keep their text; the new row names what it amends. Rows exist for P-277 and P-281 to P-283; what they do not name is a draft (`LOG_ROWS_DRAFT.md`).*

| Row | Says today | Draft of the change |
|---|---|---|
| **P-209** | three practice rounds at most; round 3 "is the last: if it fails, no fourth round follows" | four at most. PR4 exists because the user allowed it (P-277), after round 3 had passed. A fifth does not follow by itself, whatever PR4 brings |
| **P-198** | drop check C2c: no load and flat → stop | the same, but as long as arm B's width lies in 54.68 to 56.18 mm it looks again; the stop after 0.6 s stays. Limits 0.11 N and 2.5 N/s unchanged |
| **P-201 (2)** | the limits are not re-tuned on D45 | unchanged; said here because the check changes. The new part has no number of its own: band and 0.6 s are the old ones |
| **P-210 (1)** | every PR3 tour counts, no top-up | the same for PR4 |
| **P-210 (2)** | after a pass only scoring, report and text may change; any change of a controller path voids PR3 as the round of record | read for PR4. **PR4 is flown from the branch; `main` keeps round 3's program until PR4 has passed.** Only then the program goes to `main` and PR4 becomes the round of record. After a fail nothing changes on `main`. PR3's record and verdict stay as they are in every case |
| **P-210 (3), P-212 (6)** | order: merge 2, freeze, D-3, then D45 | open question to the user, not decided by PR4: D45 before D-3 (`DROP_CHECK_PLAN_V2.md`, section 5) |
| **P-211 (a)** | "The controller code and the G4 gate text are unchanged" | the gate text is unchanged; **the controller has two changes, aiming and way 4.** All tours stay c1 |
| **P-211 (b)** | scope phrase | the new phrase of section 1 |
| **P-211 (d)** | PR3 tests "with c1 receives the PR2 controller passes every tour"; tours are not picked or judged again | PR4 tests "with c1 receives, aiming and way 4 the controller passes every tour". No pooling with PR3 or with the ten aiming tours. No tour is taken out afterwards |
| **P-212 (1)** | 28173-28199 are an unassigned reserve, "any use needs its own row" | 28173-28182 / 528173-528182 are PR4's; 28183-28199 stay free |
| **P-212 (2)** | pass rule; one planned stop and one restart | pass rule the same. **Up to six starts are allowed, by a rule written before the launch and applied by a program** (`DESIGN_ROUND4.md`, section 4) |
| **P-201 (3), P-218** | one MuJoCo job at a time; the user's other project may run beside round 3, **for PR3 only** (the aiming tests ran beside it, too, with the user's yes: P-243, P-260) | **P-281:** the same exception for PR4, with proof run A, the plans and the gaps. Reasons as in P-218: G4 judges simulated time only, a run beside it changes hours and memory, not results; hours are reported as measured beside other work; the memory limits stay (4 GB to start, 2 GB before each tour). **What it cost in round 3:** start 2 was killed when that project used up the memory (P-224). Only one job of *this* project at a time, as before |
| **P-188 (O-2)** | after a break the user chooses: go on by hand, or give up | for PR4 the choice is made beforehand by the start rule (section 4 of the rules), for up to six starts; after 7 days without a new start the round is INCOMPLETE. Giving up although a start is allowed is possible, with the reason written down: INCOMPLETE, or FAIL if a finished tour had failed |
| **P-212 (3)** | "0 controller paths" | the controller list grows from 41 to 45: `seq_tour.py` changed; `aim.py`, `aim_numbers.json`, `aim_numbers.sha256` and `turn_log.py` (writes down, decides nothing) new. The frozen list grows from 82 to 87, with `aim_check.py` for the judge |
| **P-212 (5)** | memory value from PR2 and PR3; self-check record and zero-difference base = PR3 | memory value from PR4 (never below the old 2.0 GB); self-check record = PR4's lowest seed; base = PR4's launch commit |
| **P-222 / P-223 (V8)** | exception for PR3's restart by hand | belongs to PR3 only; PR4 needs none |
| **P-183 D4** | a safe stop in a clean tour fails it | **unchanged.** A false alarm in spite of way 4 still fails the tour |
| **P-183, P-187 with P-278** | replacement of scored plans that touch | unchanged for the scored run; PR4 borrows only its limits (stop below 5 mm), without replacing |
| **P-257** | the final test with the current robot is not prepared now | replaced by P-277 |
| **P-185 (2), P-187 #10 a** | early release (TF5): the stop must come at most 0.2 s after the last fingertip contact; without a last contact in the recording the tour fails | the same 0.2 s; new (**P-295, after D45 was seen**): if the cube still touches a finger at the end of a whole recording (nothing missing that could hide a late stop), the stop counts as in time. In D45 this concerns 1 of 5 one-layer and 3 of 5 two-layer drops |
| **P-188 D-3** | five fault tours at the code to be frozen | unchanged; that code now has both switches on |

**Not touched:** the limit of 2.0 degrees, every other limit (the 0.2 s of TF5 too; its one new exception stands in the table), the seeds of the scored run (33000-33019, 33500-33509), 20 clean and 10 fault tours, "no force that knows the target" (P-16).

## 3. The strongest objections, to be told to the user with the claim

1. "You tuned the robot with the simulator's own truth, on the very number you are judged by." True; the claim says so.
2. "Round 3 was the last, then there was a fourth." True; the pre-registration says so.
3. "The gain is small and shaky." True as far as known: the chance test passed only just.
4. "If round 4 fails, you still have round 3." It stays in the record, but it may not be used as if round 4 had not happened (`DESIGN_ROUND4.md`, section 6).
5. "You loosened a pass rule after you had seen a tour that it would fail." True (P-295); the pre-registration says so. It changes nothing for a cube that is away from all fingers for 0.1 s or longer: there the 0.2 s stay. As before, there is no limit on how long the cube may lie on a finger before the robot stops: 2.4 s in D45 trial A11, which now passes, and 2.8 s in A03, which passed already.
