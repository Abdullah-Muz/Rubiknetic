# G4 practice round 4 (PR4): rules, draft 1

**DRAFT, 2026-12-27. NOT APPROVED: only the preparation is (P-277).** No tour, plan or freeze is started from this page. The user sees rules and claim before the first tour. **Not final before the root cause analysis (D66) is in: section 9 is kept free for it.** Labels: `FACT` with its source, everything unmarked is `PROPOSAL`.

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

## 1. What flies

The robot of round 3 with **two changes, both on in every tour**, each with its own switch, both written into every record:

| Switch | What it does | What is known |
|---|---|---|
| `AIM` | arm A's hand is turned by a fixed angle (at most 1.0 degree) at the receive before a half turn. The angle follows from the plan and one file of fixed numbers, whose checksum stands in every record and in the frozen list | ten development tours: less twist, chance test 0.043, size uncertain, no half turn brought from above the limit to below it (P-271, P-272, P-275) |
| `A7D_FINGERS` (way 4) | before a stop for "dropped" the robot looks again as long as arm B's fingers stand at a cube's width, at most 0.6 s | on recorded releases only; the ten tours could not test it (P-272) |

Everything else as in round 3: compiler and its settings, one-layer receives (c1), limits, retries, sensor noise. With both switches off the program is round 3's.
**Aimed is** every half turn whose receive by arm A comes directly before it. A half turn before arm A's first receive, after a carry in the same grip, or as the second in one grip gets no angle; the record names it. (`FACT`: 2 of 37, 0 and 0 so far.)

## 2. Tours

| Rule | Value | Where it comes from |
|---|---|---|
| Number | **10** | as round 3 (P-212 (2)). More tours prove more, but each one can fail the round: at 1 of 27 half turns above the limit (P-271) and about 2 half turns per tour, ten tours pass in about 1 of 2 cases, twenty in 1 of 4 |
| Seeds | **28173 to 28182**, moves 528173 to 528182 (seed + 500000), the whole block | first ten of the free reserve 28173-28199 (P-212 (1)); inside the robot's list of allowed seeds |
| Choice | **none.** Not picked for half turns or anything else | the ten aiming tours were picked; this round must stand for ordinary six-move tours |
| Hold | c1 in every tour | P-211 (a) |
| Used before? | **no** (`FACT`, 2026-12-27: all 13,725 files on all branches searched for 28173-28199 and 528173-528199; found only as the end of a range, in tests that refuse them, or as chance numbers; no plan, trial or record) | repeated just before the plans are made |

**Plans:** compiled with round 3's settings, then round 3's plan gate, then the gap check with the turned hand. A plan that fails the gate goes back to the user, it is not skipped (as round 3). **A plan that touches, or a gap below 5 mm: the work stops and the user decides** (the limits of P-278, which itself speaks of scored plans). Plans, angles and trial list are committed together before the first tour.

## 3. Pass and fail

**The round passes only if all ten tours pass G4's rules without any exception and the run is complete** (P-212 (2), P-200 (1)). No reason was found to change it.

| Counts as fail | |
|---|---|
| any G4 limit broken in any tour | a turn above 2.0 degrees, a contact, a drop, a false drop alarm, a wrong move, a handoff that moves the cube too far, a refused receive that ends the tour |
| the record does not show both switches with exactly the registered value, or an angle that is not the table's | the changed judges refuse it |
| the pose check of the handoffs is FAIL or cannot be made | as round 3 |
| the planned stop and restart does not work | as round 3 |

**No top-up, no second try, no tour taken out afterwards, for whatever reason.** Every tour that runs counts and is reported.
A carry that moves the cube more than its warning value is a finding, not a failure (P-187).

**Expected** (`INFERENCE`, second reader `30384ac5`): the round passes in about 5 of 6 cases by the curve, in about 1 of 2 by count alone. Way 4 will probably never act: about 12 of 100 rounds on round 2 and 3's releases, fewer on the ten new tours.
**What ten of ten would show:** a failure rate per tour of at most 26 % (95 % bound). It is a check that nothing breaks, no proof that the scored run will pass.

## 4. Stops and restarts, fixed beforehand

Round 3 needed an exception for a restart by hand (V8, P-222), made after its launch. This time the rule stands first.

**Why a restart cannot help the result:** the simulation gives the same numbers every time (`FACT`: replays equal bit for bit, D41, P-265 and others). A tour that broke off is flown again from its beginning with the same seed and plan. A finished tour is never flown again.

| Case | Rule |
|---|---|
| Planned | after the first record the run is stopped and restarted once, on purpose |
| Low memory before a tour | the runner waits, at most 6 hours, then stops (P-186 (3)). Same command again |
| Killed for memory, window closed, power cut, restart of the computer | same command again. The cause is written down with the system's own lines **before any record is opened** |
| How often | **at most 6 starts in all,** the planned one included. This is already the limit in G4's rules (`criteria.MAX_STARTS`). After that the round is INCOMPLETE |
| **The same tour breaks off twice without a kill from outside** | INCOMPLETE: this is a fault of the program, a third try would end the same way |
| The program reports an error inside a tour | that is a record, and it fails |
| Any change of a frozen file between two starts | the runner refuses; the round is void |

Nobody opens a record before the last tour has ended or the round is INCOMPLETE. Allowed are the launcher's lines (tour finished, time, memory).
The run has its own window on the desktop, outside any Claude session; it needs 4 GB free to start and 2 GB before each tour (round 3's values; one tour uses about 0.7 GB, `FACT` round 3).

## 5. What is written down to explain a failure

- per receive: the angle and its source; per half turn: aimed or not, and why not; crookedness before and after, twist;
- per release: both rules' answers (`present_rule`, `fingers_waited`), arm B's width, the load, what really happened to the cube;
- the reckoned chance of a false alarm at every release, under both rules, after the round;
- the table of `DROP_CHECK_PLAN_V2.md`, section 6, says which of the two changes a failure belongs to, or "not separable".

**No comparison copies.** They cost about 100 simulated seconds per tour, step 3 has already measured the angle with them, and a round must fly exactly what the scored run flies. The price: this round cannot say how large the gain is.

## 6. After the round

| Result | What follows |
|---|---|
| **Pass** | the changes go to `main`; PR4 becomes the round of record in place of round 3; then only scoring, report and text may change (P-210 (2) read for PR4). The drop test D45 (before the freeze, P-198), the freeze and the five fault tours D-3 follow in the order the user has decided. **The scored run is a question of its own** |
| **Fail** | **no fifth round by itself.** Cause analysis from the records, then the user decides. Neither change is kept as "passed", also if only one failed. The robot on `main` is still round 3's |
| **Incomplete or void** | reported as such, the user decides. No partial result |

Either way the round is reported with all its tours, and rounds 1 to 3 stay recorded as they are. After a fail, today's robot has not become better: its known risks stay (P-227), and round 3 may not be presented as if this round had not happened.

**What D-3 and D45 then need:** D-3 (seeds 28135, 28137, 28139, 28141, 28143) flies the code to be frozen, so with both switches on and new plans' angles; its early release (28143) also shows way 4 at a real drop. D45 can run on today's robot and be read for both rules afterwards (`DROP_CHECK_PLAN_V2.md`, section 5).

## 7. Proof before the round, and hours

| Run | What it shows | Hours |
|---|---|---|
| **A. One aiming tour of step 3 (887105) with the new program, both switches on.** At its first release the check is told once "no load", so that way 4 must act | the new program flies **exactly** what step 3 flew (bit for bit), its own angles are the table's, and way 4 waits, says "ok" and changes no motion | 1.7 (1.5 to 3) |
| B. A round 3 tour with both switches off | equals round 3 | 1.9: **can be dropped.** The change consists of whole added lines behind switches (a test compares the texts), so with switches off the same lines run; and run A would already differ if something else had changed |
| C. A release with noise chosen so that today's rule stops | that way 4 acts on real noise | 2.4: **can be dropped.** Run A makes it act on the real robot program, and recorded signals with 600 noise draws have shown the rest |

| | Usual | Range | Source |
|---|---|---|---|
| Proof run A | 1.7 | 1.5 to 3 | step 3's hours without the copies |
| Ten plans, one after the other, with gap check | 2.3 | 2 to 3.5 | step 3: 2.1; round 3: 3.4 |
| Ten tours | 23.4 | 19 to 33 | round 3: 23.4, single tours 1.7 to 3.6 |
| **Together** | **27.4** | **23 to 40** | the user was told 34 to 38 (P-277) |

One tour is the most that a cut-off can cost: 1.7 to 3.6 hours.

## 8. Order

Root cause analysis read, section 9 filled → second reader → rules and claim shown to the user → **his yes to the first tour** → rows in the log → the branch goes to `main` in one step → seeds searched again → proof run A → plans, angles, gap check, one commit → the ten tours.
**Until his yes nothing goes to `main`:** a changed controller there would void round 3 as the round of record (P-210 (2)).

## 9. FREE: findings of the root cause analysis (D66)

*Nothing is entered yet; its interim note was not pushed when this draft was written.* To be decided from it: does it name a cause that these two changes do not touch? Must a rule above change? Is another value worth recording?

## 10. Open

The size of the angle's gain; whether way 4 works on a real false alarm; the order of D45 and D-3; everything section 9 may bring.
