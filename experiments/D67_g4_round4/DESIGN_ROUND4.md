# G4 practice round 4 (PR4): rules

**APPROVED by the user, 2026-12-27: P-281** (test run, plans and ten tours by these rules, beside his other project)**, P-282** (words for a pass of the scored test)**, P-283** (today's table). Programs read by a second reader at `371a3d5c` (`73730329`). Not covered: the merge of the robot program into `main`, D45, D-3, the freeze, the scored run. **In these rules, but not in the words of P-281:** the 7 days (section 4); arm B's open fingertip at 2.2 mm that does not stop the work, and that unmeasured paths and table, stand or cube do stop it (section 2); that starts which never reached the runner do not count (section 4); that the user decides if the judges disagree (section 3). They are named in the row of the start. Labels: `FACT` with its source, everything unmarked is a rule. Read with it: `CLAIM_ROUND4.md`, `FOR_THE_USER_ROUND4.md`, `LOG_ROWS_DRAFT.md`, run card `experiments/E9_scored_g4/pilot_r4/RUN_CARD.md`.

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

## 1. What flies

The robot of round 3 with **two changes, both on in every tour**, each with its own switch, both named in every record:

| Switch | What it does | What is known |
|---|---|---|
| `AIM` | arm A's hand is turned by a fixed angle (at most 1.0 degree) at the receive before a half turn. The angle follows from the plan and **one file of fixed numbers** (`aim_numbers.json`; its checksum stands beside it, in every record and in the frozen list) | ten development tours: less twist, chance test 0.043, size uncertain (P-271, P-275). It lays the cube near arm B's roll axis, by forecast (`RCA_G4.md` version 2, `09197599`; review `67825e1b`: agreed with points) |
| `A7D_FINGERS` (way 4) | before a stop for "dropped" the robot looks again as long as arm B's fingers stand at a cube's width, at most 0.6 s | on recorded releases only; the ten tours could not test it (P-272) |

Everything else as in round 3: compiler and settings, one-layer receives (c1), limits, retries, sensor noise. With both switches off the program is round 3's (`FACT`: a test compares the two texts).
**Aimed is** every half turn whose receive by arm A comes directly before it. A half turn before arm A's first receive, after a carry in the same grip, or as the second in one grip gets no angle; the record names it. (`FACT`: 9 of 392 in all 207 stored plans.)
**New in the record, read by no decision** (`turn_log.py`, simulation truth, audit only; a test shows it): for every turn the cube's place and arm B's axis in arm A's hand before the grip, gripped, every 22.5 degrees of the roll, and before the fingers open.

## 2. Tours

| Rule | Value | Where it comes from |
|---|---|---|
| Number | **10** | as round 3 (P-212 (2)). More tours prove more, but each one can fail the round: at 1 of 27 half turns above the limit (P-271), counted alone, ten tours pass in about 1 of 2 cases, twenty in 1 of 4 |
| Seeds | **28173 to 28182**, moves 528173 to 528182 (seed + 500000), the whole block | first ten of the free reserve 28173-28199 (P-212 (1)); P-281 |
| Choice | **none.** Not picked for half turns or anything else | the ten aiming tours were picked; this round must stand for ordinary six-move tours |
| Hold | c1 in every tour | P-211 (a) |
| Used before? | **no** (`FACT`, 2026-12-27: all 13,725 files on all branches searched for 28173-28199 and 528173-528199; found only as the end of a range, in tests that refuse them, or as chance numbers) | repeated just before the plans are made |

**Plans:** round 3's settings, then round 3's plan gate, then all gaps, also with the turned hand. A plan that fails the gate goes back to the user, it is not skipped. **A contact, a target not reached, a path not measured, or a gap below 5 mm: the work stops, the user decides about the round; no plan is exchanged** (one exception: arm B's open fingertip passes the cube at 2.2 mm in every plan; named, no reason to stop. A gap below the planner's own limit but above 5 mm is named, too) (limits of P-278, which itself speaks of scored plans). Plans, angles, list and gaps are committed before the first tour.
**How long arm A is off its planned pose** (`FACT`, `seq_tour.py`): from its way to the turned target (l. 746) until the re-centring, which the turn begins with (l. 1035, 811). There arm A turns back to the planned direction with the cube in its hand, **before** arm B comes. So the hand is not turned during the half turn; the cube is, in the hand. Only along the world's x arm A stays up to 3 mm beside the plan until it lets go or a carry begins. Confirmed in step 3's records: 27 of 27 went back; arm B's axis in arm A's hand differs from the copy without the angle by 0.04 degrees on average, asked were 0.50. If the re-centring found an error above 5 mm it would do nothing and arm A would stay turned (largest so far 3.1 mm).
**Measured** (`gaps_aimed.py`, `gaps_after.py`): in, closed, arm B away, arm A's way back; then arm B's way to the turn, the turn, its open hand, and what follows until arm A lets go or a carry has led it to a planned posture, each for arm A as flown and for arm A still turned.
**A target arm A cannot reach with the angle:** in a tour the robot would stop with a program error (`handoff.py`, `a_ik_local`), which is a failed tour. The plan check uses the robot's own tolerance (0.01 mm; the planner's is 0.1 mm) and finds it before. **Then the work stops and the user decides: no smaller angle, no other plan.**
`FACT`, for comparison: in the ten aiming tours no contact between the arms, or of the robot with table, stand or cube beside the pads, was recorded in any phase. The records hold no gaps; measured before those flights were only the ways to the turned targets and arm B's way out (smallest 12.0 mm). That says nothing about other plans. **Tried on the real shapes** (`FACT`, coordinator, 2026-12-27, `982e0d4a`), 887114: ways to the turned targets 12.1 mm; 57 paths after them, all reached, no contact, smallest that counts 10.6 mm.

## 3. Pass and fail

**The round passes only if all ten tours pass G4's rules without any exception and the run is complete** (P-212 (2), P-200 (1)). No reason was found to change it.
**As soon as one finished tour has failed, the round is FAIL, whatever happens afterwards:** a break, a stop by hand, an unreadable report. The screen shows after each tour whether the robot stopped; the run goes on all the same.
**INCOMPLETE** means that not all tours were flown and none of the finished ones failed. It is "not passed", is reported with all its records, and is no ground for another round by itself. Not starting again although a start is allowed is INCOMPLETE too, with the reason written down (`run_pilot.sh --end "why"`).

| Counts as fail | |
|---|---|
| any G4 limit broken in any tour | a turn above 2.0 degrees, a contact, a drop, a false drop alarm, a wrong move, a handoff that moves the cube too far, a refused receive that ends the tour |
| the record does not name both switches with exactly the registered value, an angle is not the plan's, or an unknown setting appears | both judges refuse it, each with its own reckoning from the plan |
| the pose check of the handoffs is FAIL or cannot be made; the planned stop and restart does not work | as round 3 |

If one judge fails a tour and the other passes it, the round is neither passed nor failed; the reading names the tour and both words, also when the round broke off, and the user decides. **No top-up, no second try, no tour taken out afterwards, for whatever reason.** A carry that moves the cube more than its warning value is a finding, not a failure (P-187).

**Expected** (`INFERENCE`, second reader `67825e1b`; odds of the twist, with 5 % false alarms in 20 tours assumed): the round passes with **0.82** (10 to 90 %: 0.61 to 0.95) by the curve, **0.55 by count alone.** Way 4 will probably not act.
**What ten of ten would show:** a failure rate per tour of at most 26 % (95 % bound). It is a check that nothing breaks, no proof that the scored run will pass.

## 4. Stops and restarts, fixed beforehand

Round 3 needed an exception for a restart by hand (V8, P-222), made after its launch. This time the rule stands first, and a program applies it (`starts.py`, tested).

**Why a restart cannot help the result:** the simulation gives the same numbers every time (`FACT`: replays equal bit for bit, D41, P-266). A tour that broke off is flown again from its beginning, same seed, same plan. A finished tour is never flown again.
**After any break: the same command again.** At most **6 starts in all** (already G4's limit, `criteria.MAX_STARTS`). The stop after the first record is on purpose and uses one of them, so **four breaks are survived.** A start that never reached the runner (no memory, window closed while waiting) does not count.

| How the start ended (first line that fits) | Called |
|---|---|
| no line about the end | **from outside:** the launcher itself was ended. A program error always comes back to the launcher, which then writes a line. If the computer's start number has changed: restart or power cut; if not: window closed |
| Ctrl-C, or exit 129, 130, 143 | **from outside,** by hand |
| the kernel killed **a process of this run** for want of memory (recognised as below) | **from outside,** memory |
| the runner waited 6 hours in vain for memory before a tour (P-186 (3)) | **from outside,** no memory |
| exit 137 without such a line | **from outside:** no program of ours kills itself like this |
| a worker vanished, and the kernel killed something for want of memory that is not clearly ours | **not known** |
| **anything else:** error text, crash, a worker that vanished without a kernel line | **from inside** |

**The first "from inside" or "not known" in a tour allows another start and is reported. A second one in the same tour, of either kind, or 6 starts used: INCOMPLETE. Nobody starts again within 7 days of the last sign of life: INCOMPLETE** (the programs write it down themselves).
**What counts as our own kill:** the kernel's process numbers are not those seen inside Ubuntu, so they are not used. The launcher notes every 5 seconds the name and memory size of its own processes and of every other python process it can see. A kernel line is ours if one of our processes has the same name, a size within 0.5 % (about 6 MB), and vanished within 30 seconds of it. If another python process of that size vanished then, too, it is **not known,** never ours by guess. (Round 3, `FACT`: three python processes were killed within three minutes; the nearest in size to ours was 1.0 % larger and three minutes later.) Not seen are processes in another Linux on the same computer. A real kill has not been tried; if the sizes did not agree after all, the word would be "not known". The cause is written down before any record is opened. An error that the program catches inside a tour is a record, and it fails. A changed frozen file, or another commit than at the first start: refused.
Nobody opens a record before the end. The run has its own window; it needs 4 GB free to start and 2 GB before each tour (round 3's values).

**Beside other work on the same computer** (P-281): round 3's exception P-218 also for this round, proof run A, plans and gaps included. Results do not depend on the load; hours are reported as measured beside other work; the memory limits stay. The programs refuse only when another simulation of *this* project is running. The other work can use up the memory and end a start, as in round 3 (P-224); the rule above covers that.

## 5. How a failure is read: rules fixed now, a finding and never a verdict

`turn_reading.py` applies them. Numbers from `RCA_G4.md` version 2, section 10. **A turn above 2.0 degrees gets every name that fits:**

| Name | Rule |
|---|---|
| forecast error | aimed, and the cube lies more than **0.5 degrees** from the forecast before arm B grips |
| unusual drag | the cube follows the swinging axis by more than **0.85** (usual: 0.5 to 0.7) |
| roll | more than **half** of the twist is about the axis of the turn |
| turned by itself | more than **0.3 degrees** in arm A's hand while arm A holds alone and does not carry |
| not explained | none of these |

(`FACT`: 887114 t16, the one turn above 2.0 in the ten tours, is read as forecast error, 1.29, and unusual drag, 0.93.)

**Every release where way 4 waited** is judged by the cube's place in arm B's hand: from the closed grip to the end of the release it may move by at most **1 mm and 2 degrees**, and it must sit within 4.5 mm of the usual depth. `FACT`: "1 mm against the plan" would call 124 of 168 good releases of PR3 and the aiming tours bad; against the closed grip the largest is 0.14 mm. **Not a pass rule, because** the limits were chosen on tours already seen, a new pass rule would make PR4 stricter than the gate it practises for, and G4's own limits judge a real loss or slip anyway. "NOT AS IT SHOULD BE" is reported with the result, and the user sees it before he decides anything.
Also reported: both rules' answers at every release, the load, the chance of a false alarm under both rules.

**Was the hand really turned?** No judge can see that; proof run A and the frozen program carry it. `turn_reading.py` therefore also gives the forecast's miss over all aimed turns (step 3: 0.31 deg² in 27 turns); a hand that did not turn would show there.

**No comparison copies.** Step 3 has measured the angle with them, and a round must fly exactly what the scored run flies. The price: this round cannot say how large the gain is.

## 6. After the round

| Result | What follows |
|---|---|
| **Pass** | the branch goes to `main` by a true merge, so that the launch commit stays in main's history. Check: no frozen path differs between launch commit and merge (other commits on main are fine if they touch none). PR4 becomes the round of record; its launch commit is the base of the self-check and of the zero-difference check. Then D45, freeze and D-3 in the order the user has decided. **The scored run is a question of its own** |
| **Fail** | **no fifth round by itself. `main` was never touched, so nothing has to be taken back:** its robot is still round 3's. Neither change is kept as "passed", also if only one failed |
| **Incomplete or void** | reported as such, the user decides. No partial result |

Records and reports go to `main` in every case, without the robot program. Rounds 1 to 3 stay recorded as they are. After a fail today's robot has not become better (P-227), and round 3 may not be presented as if this round had not happened.
**What D-3 and D45 then need:** D-3 (seeds 28135, 28137, 28139, 28141, 28143) flies the code to be frozen, with both switches on; its early release (28143) also shows way 4 at a real drop. D45 can run on today's robot and be read for both rules (`DROP_CHECK_PLAN_V2.md`, section 5). Their launchers name main's folder and round 3; that is to be changed then.
**What changes for the freeze** (`FACT`, reader `308e5298`; to be done only after a pass): the frozen list becomes **95 paths** (today with the freeze edits and D64: 90). Freeze patches **04** (`tests/test_g4_criteria.py`) and **06** (`tools/verify_g4.py`) conflict with this branch, one place each, so the series must be made again, with new checksums and a reader. Of the gap check's patches, **B2, B3 and B4** need new versions. `gap_check.py` itself must learn the angle for the scored plans, with a new checksum in the log.

## 7. Proof before the round, and hours

| Run | What it shows | Hours |
|---|---|---|
| **A. Aiming tour 887114 of step 3 with the new program, both switches on.** At its first release the check is told once "no load", so that way 4 must act | the new program flies **exactly** what step 3 flew, bit for bit; its own angles are step 3's; way 4 waits, says "ok" at the second look **with a load of at least 0.11 N,** and changes no motion; the new log changes nothing. **Both judges then read its record,** the first one that the new program has written. They may refuse only what is fixed beforehand (`judges_say`): the twist of t16 and its "missed detection", the first release (it was told something false), and the number of the draw (a development number). Anything else, or one of these missing, is DIFFERENT. This tour holds the hardest release and the largest twist on record | 2.4 (2 to 4) |
| B. A round 3 tour with both switches off | equals round 3: **can be dropped,** the texts are compared, and A would already differ | (1.9) |
| C. A release with noise chosen so that today's rule stops | way 4 on real noise: **can be dropped,** A makes it act, and recorded signals with 600 noise draws have shown the rest | (2.4) |

**Gap of proof run A:** 887114 is the only one of step 3's ten tours without a turn at arm B's own side (+x), which has lines of its own in the program (39 of 104 earlier half turns were there). Instead of a second proof run a test compares angles and turned targets of **all ten** tours, 9 of 27 at +x, with those that were flown, to the last digit. The flight itself at +x is not shown again before the round.

**If proof run A is not equal, or breaks off with a program error: no round. `main` stays untouched, and the matter goes back to the coordinator and the user.**

| | Usual | Range | Source |
|---|---|---|---|
| Proof run A | 2.4 | 2 to 4 | step 3's speed, 627 simulated seconds |
| Ten plans, one after the other, and gaps | 2.3 | 2 to 3.5 | step 3: 2.1; round 3: 3.4 |
| Ten tours | 23.4 | 19 to 33 | round 3: 23.4, single tours 1.7 to 3.6 |
| **Together** | **28** | **23 to 41** | the user was told 34 to 38 (P-277) |

## 8. Where it runs, and the order

`FACT`, checked: the runner asks for no branch name and no main. It asks for a git that works under Linux, clean frozen files, the same frozen files at every restart, and the package from its own folder. A worktree made by Windows fails the first point. So **everything runs from an own clone** (`C:\dev\Rubiknetic_pr4_run`, `make_clone.sh`, tried from GitHub: 35 of 35 model files, 5.4 GB) at commits of `g4-round4-kit` that are on GitHub. The branch contains main as of `a77ddb21` (P-280). **`main` gets nothing of it before a pass:** a changed controller there would void round 3 as the round of record (P-210 (2)).

Second reader, the user's yes and its rows in the log: done (P-281 to P-283) → clone → proof run A → seeds searched again → plans, gate, angles, second forecast, gaps; commits → `run_pilot.sh --check` → row of the start on `main`, with the launch commit → the ten tours → `after_round.sh` → report to the user.

## 9. From the root cause analysis: which table flies

**Decided by the user (P-283): round 4 flies today's table unchanged.** The better rule for quarter turns is worked out beside it from the plans (`beside/angles.json`), committed before the first tour, and read by no program of the robot.

- Why not the better rule now: nearly all its reckoned gain comes from 887114 t16, the turn that gave the idea. On PR3's 19 half turns that could have been aimed it forecasts no better (0.17 against 0.15 deg²). A test that could show the average gain needs about 35 to 100 tours.
- What this costs: **after a passed round the table is fixed for the scored run; a better one later means another round.** The second forecast helps only if the round fails.
- For another round: `aim_numbers.json` and `aim_numbers.sha256` are exchanged, no program (`FACT`: tested with such a table). Then P-271 no longer speaks for the table that flies, proof run A must be compared differently, and one test line names the new checksum.

## 10. Open

The size of the angle's gain. Whether way 4 works on a real false alarm. The order of D45 and D-3. **For the scored run:** what happens to a plan whose turned target arm A cannot reach (P-278 names only contact, small gaps and unmeasured paths); the user must decide this before those plans are compiled. Why some turns drag the cube along more fully, and why a cube turned by itself in s28165.
