# The words for the scored G4 test, to be read before the freeze

**Nothing is in force or frozen, and a yes starts nothing: no plan, no freeze, no tour.** This first part is the matter in short; the passages follow word for word, as promised (P-282).

**What a pass would claim:** in the simulation, 20 of 20 tours without a fault and 10 of 10 with a planned fault were good by rules written before. Every grip in a handoff holds one layer only; this was narrowed after round 2 had failed. Arm A aims with fixed angles from earlier simulation runs; no robot measured them.

**What speaks against it**

- **The robot we would freeze fails one tour that we know.** Tour 887114, one of ten made to test the aiming, ended with 2.12 degrees of twist in the cube's core; the limit is 2.0. Round 4's program flew it again and it came out equal (P-271, P-285). Round 4 itself was 10 of 10, in other tours.
- **Thin margin, few tours.** The largest twist in round 4 was 1.78 degrees. In new tours 1 of 54 aimed half turns was above the limit; the test has about 38.
- **The chance.** That no turn in the test goes above the limit was reckoned before round 4 at about 2 in 3; by counting it is about 1 in 2 with round 4. The failed tour is counted both times. For round 4 you were told about 8 of 10, but that was for 16 half turns; the test has about 38. Other faults come on top, so the chance to pass is lower. One bad tour means "not passed". (How it was reckoned: part 3.)
- **The angles were learned from the cube's true place in the simulator**, which a real robot does not know.
- **No tour with a planned fault has been flown with today's robot,** and the test needs 10 of 10. Five are flown after the freeze and before the test (part 7).
- **The drop check misses some drops.** In a test without aiming it let all five early releases of a one-layer cube pass; a second watch stopped all five (part 6).
- **The real arm could not do all of this.** Some movements go beyond the maker's data sheet, one of them in more than half of the turns (question 2), and the real arm does not take the kind of commands used here (joint torques, P-134).
- **Both judges read the same stored measurements.** If the measuring is wrong, both are wrong.

**What I need from you**

| | Question | I recommend | Strongest objection |
|---|---|---|---|
| 1 | May the written rules carry the words of parts 1 to 7? | yes | six of the eleven changes that make a pass more likely were decided after results had been seen, and about one (part 4, point 11) you were not asked |
| 2 | Two limits of the maker are not kept. In 2 of round 4's 10 tours arm A's second joint goes to 120 degrees; his data sheet ends at 116, his robot description, which our model follows, at 120. And in 34 of 60 turns arm B's wrist turns back faster than his 180 degrees per second, up to 565. Go on and say so? | yes, with both numbers in every report of a result | you had approved keeping both limits (P-17, P-97) and neither was built in. A robot that keeps them could not fly these tours as they are. Doing it now needs a new practice round and a new freeze, for the joint also new plans |
| 3 | "Always resumed" ends after six starts. Keep six? | yes; round 4 needed two | you read "always resumed", and power cuts alone could then fail the test. A start that waits for memory in vain counts, too |
| 4 | "Too much memory" is a crash only if our program is above 1.5 GB when it is ended, not if such a tour finishes well. Right? | yes; the number is reported. Round 4 needed at most 0.7 GB | you read "Our program using too much memory counts as a crash", without this limit |
| 5 | After round 4 the runner (`run.py`), which starts every tour, and the repeat program (`selfcheck.py`) change: both mend their own logs after a power cut, and the runner refuses other versions than round 4's. The robot's own program does not change. By the letter of P-210 (2) only scoring, report and text may change without a new practice round. Accept them? | yes | no practice round was flown with them, and one crash of the runner would end the test as not passed (rule 6). The five planned-fault tours are its first real use |

Two things that go further than your words of rule 5 stand in part 7, and six smaller things that you have not been told yet in part 8. If you object to one of them, say so with question 1.

## 1. Short phrase, behind every one-line statement of a pass

*From here on,* behind a line on the left, and in the table of part 4, everything is copied word for word from the draft (`PREREG_TEXT_R4_DRAFT.md`; a test compares them). Text between ⟦ and ⟧ is still open.

> (c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3)

Shorter still, for a passing mention:

> arm A aims by fixed angles from earlier simulation runs, not measured by a robot

## 2. The pass sentence (yours since 2026-12-27, unchanged)

> G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours. A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. A real robot would have to measure these angles itself; that has not been shown.

And what nobody may write:

> **What nobody may write about a result:** "no false alarm ever happened", "the robot measures", "the cube lies straighter", "aiming was shown to prevent failures", "the drop check was shown to work in the practice round", or any rate for real robots.

## 3. The paragraph on aiming, the drop check and the fourth round

> **The controller was changed after PR3, for the quantity that is scored** (`FACT`). (a) *Aiming.* Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. It lays the cube near arm B's roll axis; how well depends on a forecast of where the cube will lie (`RCA_G4.md` version 2, `09197599`; review `67825e1b`). The rule reads only the plan and the fixed numbers (sha256 `d2afdcefbd1aa87b43bf090e04410a6f6919b90ef1567384e8c60773df3ae051`, frozen); no value of the running simulation enters it, and only contact moves the cube (P-16). Its numbers come from the true cube pose of development runs, and it was made to lower the very quantity that G4 limits to 2.0 degrees. It was tried on thirteen half turns of PR3 (NOT DECIDED, P-256) and on ten new development tours, picked for half turns (LESS TWIST, P-271). **Nine of these ten tours would have passed G4's rules. The tenth, 887114, failed by the very quantity that aiming is for: a half turn twisted the core by 2.12 degrees with the angle, limit 2.0 (2.83 without it).** **The robot that is to be frozen is known to fail one development tour:** tour 887114 was flown again with round 4's program just before that round and came out exactly equal (P-285), so it still ends with a core twist of 2.12 degrees. Round 4 itself was 10 of 10, in other tours. Numbers of that test (chance test 0.043, passed only just; 38 % less **mean square** of the twist against copies without the angle, which is a twist about 21 % smaller; uncertain, 3 to 64 % of the mean square; against the robot of rounds 2 and 3 about 23 % of the mean square, a twist about 12 % smaller; neither is the true gain (P-275); in three of the ten tours and in 9 of the 27 half turns it was more; without the three turns that twisted most without the angle the 38 % are 22 %; no half turn was brought from above the limit to below it). The angle in the hand before a turn becomes larger, not smaller. A better rule for quarter turns was known before PR4 and was not used, because its gain rests on one turn; both forecasts were written down beforehand (P-283). In PR4 arm A aimed at all 27 half turns; the largest twist of the core in any turn was 1.776 degrees of 2.0, and the mean square over the 27 half turns 0.73 deg². PR4 has no comparison without aiming, so it does not show that aiming made it pass (P-287). **So far 1 of 54 aimed half turns in new tours was above the limit** (27 in that test, 27 in PR4), and the scored run will have some 38 (`67825e1b`): a turn above 2.0 degrees there would be no rare event (`INFERENCE`; how likely it is: §6). (b) *Drop check.* Before a stop the robot looks again while arm B's fingers stand at a cube's width, at most 0.6 s. The change was made after a reckoning on PR2 and PR3 that the check of P-198 might stop about one in four scored runs by mistake (P-227). The older check before it had stopped tours by mistake, one of them with one-layer receives (D10, s28147, handoff 13). The check of P-198 had stopped none, but in 7 of 208 one-layer releases only its second or third look was good enough. The new part has never prevented a real false alarm in a flown tour: 0 in PR4 (83 releases, 2 looked at twice, both by the older rule). (c) *A fourth practice round* was allowed after the third had been called the last (P-209, P-277). (d) G2 tested the turn itself with a cube that was not laid at an angle on purpose; it supports G4's half turns less directly than before.

**How the chance was reckoned** (the long form of the first part). That no turn in the test goes above the limit was reckoned before round 4 at about 2 in 3 (likely range: 1 in 3 to nearly 1). Simple counting gave about 1 in 4 then (1 bad half turn in 27) and gives about 1 in 2 with round 4 (1 in 54). The failed tour is counted each time. **For round 4 you were told about 8 of 10, and 1 of 2 by counting.** That came from the same table (`REVIEW_RCA_G4_2026-12-27.md`, section 2), but for 16 half turns; the test has about 38, and one bad turn is enough. Other faults, such as a false stop of the drop check, are not in these numbers, so the chance to pass is lower. One bad tour means "not passed". A second reckoning, by the root cause page itself, has about 3 in 4 for no such turn (`RCA_G4.md`, section 9: 25 % for at least one, 95 % range 0 to 74); that page says that neither of the two is better founded and asks that you see both.

## 4. What was changed, and in which direction

Point 7 of the second list, the comparison of versions and shapes with round 4, is new and stands in no decision row.

> **What makes a pass more likely** (1 to 9 approved by the user, the first six after results had been seen; 10 follows from his rule 6; 11 is recorded, he was not asked):
> 1. one-layer grips only (P-211): after round 2 had failed with the other grip;
> 2. arm A aims (P-277): after round 3, on the very quantity that is judged;
> 3. the more patient drop check (P-277): after round 3;
> 4. the exception for a planned early release, TF5 (P-295): after D45 trial A11 had shown a tour that would fail;
> 5. the second look of the drop check (P-198): after three false stops in D10. Before it, the first window without load stopped the tour;
> 6. the repairs of the carry and of the compiler (P-194, P-195): after a lost cube in D10;
> 7. a drawn tour that touches is replaced by the next draw (P-278); flown as it is, it would very likely fail;
> 8. a drawn tour in which arm A cannot reach a turned place is replaced, too (P-300, rule 1); it could not have passed;
> 9. after 120 hours of computing the run goes on (P-300, rule 6); stopped there, it would be NOT PASSED;
> 10. after a power cut in the middle of a line of its own logs the run can go on (P-300, rule 6); before, it would have ended there;
> 11. in a planned-fault tour with a failed turn (TF3, TF4) the second judge now also accepts a turn that came out as asked but outside the limits (P-297, `2a50f194`); before, it failed such a tour. The first judge always accepted it; since both must pass a tour (rule 4), it counts.
> Older, decided before D10 had flown: edges 5, 6 and the rank-8 carry are left out (P-183 D1, P-184, P-188 G-1 c); a successful second try at a handoff does not fail a clean tour (P-183 D4 (a)); TF5's 0.2 s count from the last contact (P-185 (2)) and its second way to stop is accepted (P-187 #10 a). More practice rounds than planned were flown (two were allowed, then three, then four): that does not change the scored run's rules, but it gave more tries to find a robot that passes.

> **What makes a pass harder:**
> 1. one crash of our own program ends the run as NOT PASSED, also in a repeat after 30 good tours, and so does a second interruption without a shown cause (P-300, rule 6); the verdict program finds it in the logs by itself; before, both were resumed;
> 2. every tour lost in flight is flown once more after the run and must be identical (rule 6), and without that there is no PASS; before, only two tours were;
> 3. a release in which arm A's fingers were never seen to part fails its tour (rule 3); before, one judge passed it;
> 4. both judges must pass the run and agree on every tour (rule 4); before, one judge decided;
> 5. a failed planned-fault tour after the freeze keeps the scored run from starting (rule 5);
> 6. a clean tour also fails by the guards added after D10: start guard, carry loss, empty hand (P-195, P-197); a record that does not name aiming and the more patient drop check with their registered values fails (P-277);
> 7. the first scored start is refused unless versions, robot model and tables are those of PR4 (`run.py`; new, no row of its own).
> **Two more changes do not make this run harder to pass; they only take away a second try,** because the run was no pass before either: a program error in a planned-fault tour makes it NOT PASSED instead of INVALID (rule 2), and a run that stops with tours missing is NOT PASSED instead of INCOMPLETE (P-192 NR1 a, P-202 (2) F2).

**Earlier decisions that changed:**

| Row | Said | Holds now |
|---|---|---|
| P-183 D9, D2; P-187 #12 a | both grips, balanced; even seeds one layer, odd seeds two | one-layer grip (c1) in every tour (P-211) |
| P-193 (e), P-209 | at most two practice rounds; then three, and "round 3 is the last" | four. PR4 exists because the user allowed it (P-277), after round 3 had passed. A fifth does not follow by itself |
| P-198 | drop check: no load and flat, then stop | the same, but as long as arm B's width lies in 54.68 to 56.18 mm it looks again; the stop after 0.6 s stays, and so do the limits 0.11 N and 2.5 N/s (P-277, P-284) |
| P-211 (a) | "the controller code and the G4 gate text are unchanged" | the gate text is unchanged; the controller has two changes, aiming and the more patient drop check (P-284) |
| P-211 (b) | scope phrase of every pass statement | the new phrase of §5.7 |
| P-211 (d) | PR3 tests "with c1 receives the PR2 controller passes every tour" | PR4 tested "with c1 receives, aiming and the more patient drop check the controller passes every tour". No pooling with PR3 or with the ten aiming tours; no tour is taken out afterwards |
| P-210 (2) | after a pass only scoring, report and text may change | read for PR4: any change of a controller path voids PR4 as the round of record. Two programs beside the robot's own change after PR4 although they are neither scoring nor report: the runner (`run.py`) and the re-run tool (`selfcheck.py`), §0 item 12. ⟦AFTER ROUND 4: the user's word on this exception⟧ |
| P-212 (1) | seeds 28173 to 28199 are a reserve | 28173 to 28182 were PR4's; 28183 to 28199 stay free |
| P-212 (2), P-188 (O-2) | one planned stop and one restart; after a break the user chooses | for PR4 up to six starts by a rule written before the launch; it needed two |
| P-212 (3) | no controller path changes | the controller list grew from 41 to 45; the frozen list from 82 to 87, and with the freeze to 97 |
| P-212 (5) | memory value from PR2 and PR3; self-check record and base from PR3 | memory value from the largest of PR2, PR3 and PR4 (still 2.0 GB); self-check record `PR4/s28173`; base PR4's launch commit |
| P-185 (2), P-187 #10 a | TF5: the stop must come at most 0.2 s after the last contact; without a last contact the tour fails | the same 0.2 s, with the one exception of P-295 (§5.5) |
| P-183 D6, P-187 | a drawn tour is replaced if it cannot be planned or compiled or has no place for its fault | also if a path touches (P-278) or arm A cannot reach a turned place (P-300) |
| P-188 D-3, P-199 (3), P-201 (3), P-210 (3), P-212 (6) | planned-fault tours before the freeze, then D45 | D45 (done, P-294), freeze, planned-fault tours, scored run (P-290) |
| P-187 #18 a | 120 hours: stop and ask | 120 hours: go on and tell the user (P-300, rule 6) |
| P-257 | the final test with the current robot is not prepared now | replaced by P-277 |

> **Not touched:** the limit of 2.0 degrees and every other limit, the 0.2 s of TF5 included; a stop in a clean tour fails it (P-183 D4); the seeds of the scored run (33000 to 33019, 33500 to 33509); 20 clean and 10 fault tours; no force that knows the target (P-16).

## 5. The exception for the planned early release (fault TF5)

It was needed for 4 of the 10 cubes dropped in D45, one of the 5 with the one-layer grip: without it such a planned-fault tour would fail although the robot had stopped.

> **One exception (P-295, user, 2026-12-30):** if no last contact exists and
> the last trace sample, at or after the decision, still has a fingertip force of at least 0.05 N on the cube, the stop
> counts as in time, without a latency. **Disclosed: made after a result was seen** (D45 trial A11, unscored, P-294: the
> robot had stopped, the cube ended against arm B's finger). It needs a whole recording (finite values, begun before the
> support loss, no more than one row missing in a place). The time from the support loss to the decision has no limit,
> with or without the exception (D45: up to 2.9 s, the cube lying on a finger); it is reported.

## 6. What the drop check did not see

> **At an early release of a one-layer cube the drop check alone did not see the drop; the watch that follows it did** (D45: the check passed 5 of 5 such drops, the watch stopped all five). Every report on the drop check says so.

## 7. The planned-fault tours fly after the freeze (with your rule 5)

> The five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; all c1) are flown **after** the freeze and before the scored run, at the frozen code (P-290, which changes the order of P-188 D-3). They had not been flown when this text was frozen. Their result stands in the decision log and in the G4 report, whatever it is. It changes no rule, no limit and no criterion of this text.

> **If one of them fails, the scored run does not start** (P-300, rule 5, as the user read it: "If a planned-fault practice tour fails after the freeze, the scored test doesn't start. We find the cause, then you choose."). No tour is flown a second time for it. The cause is worked out from the records, and the user then chooses. If the robot's program has to change, this text no longer holds for it: a new practice round and a new freeze come first (P-210 (2)).

Two things here go further than the words you approved: no tour is flown a second time, and a change of the robot's program needs a new practice round and a new freeze.

## 8. The six rules

As you read them:

> **The six rules of P-300 (2026-12-30, before any scored plan existed), word for word as the user read them:**
> - **Rule 1** (§3.3 (3), (4), (6)): "If arm A can't reach a position in a drawn tour, the next one drawn replaces it, within the same 5% limit."
> - **Rule 2** (§5.6, §7.3): "If our own program crashes during a planned-fault tour, the test counts as not passed. The written rules contradict themselves here."
> - **Rule 3** (§5.5, §8): "If the drop check never saw arm A's fingers open, the tour fails, because nothing was checked."
> - **Rule 4** (§5.6, §2): "The test only passes if both judges say so and agree on every tour. The second judge is frozen too."
> - **Rule 5** (§0.15, §10 item 11): "If a planned-fault practice tour fails after the freeze, the scored test doesn't start. We find the cause, then you choose."
> - **Rule 6** (§6, §7.3, §7.6), Fixed rules for interruptions and long runs: "An interruption from outside, such as a power cut, a restart or low memory, is always resumed. Lost tours are flown again and must come out identical." "One crash of our own program ends the test as not passed, even in a repeat after 30 good tours. Our program using too much memory counts as a crash." "A second interruption without a provable cause also ends it as not passed." "After 120 hours of computing, the run continues and I tell you, instead of stopping. This makes passing easier; I expect about 60 hours."

**What your words did not say, and what you have not been told yet** (the limit of six starts and the memory are questions 3 and 4 above):

1. **A closed window, Ctrl-C or a kill by hand** counts as "cause not shown". The second one ends the test as not passed.
2. **A start that waits six hours for memory in vain** loses no tour, but uses up one of the six starts.
3. **"Within the same 5 % limit"** means in practice: at most one replaced tour among the 30. With two, nothing is frozen and you are asked.
4. **Neither judge may be repaired** for this run. If one is shown to be wrong, the result stays "not passed", and what follows is a new decision of yours.
5. **A lost tour whose repeat is not identical** makes the test invalid. That is no pass, but it would allow a new test.
6. **A planned-fault tour that neither passed nor failed** (it broke off, or the judges disagree) is not in your words of rule 5. You are asked before the scored run starts.

What ended a start is written down by the assistant, with the evidence. The programs check what they can see by themselves.

**What was added to the programs after your yes, so that they do what you read** (read twice by a second reader, the last small repairs taken over as given; applied nowhere):

| Change | In plain words | Passing becomes |
|---|---|---|
| `Y7`, the judge | "Passed" has to be proven: every start and every repeat ended well or has its cause written down, every lost tour was repeated identically, and the second judge was asked and agrees. A crash of our own is "not passed" whatever anybody writes. What is unknown is "not yet" | harder |
| `Y8`, the start program | Before every restart it asks the judge whether the run may go on. It also refuses to start while the recorder is not running, the program that writes down what else happens on the computer | harder |
| `Y9`, the runner | After a power cut in the middle of a line of its log the run can go on; the torn piece is kept and named. Until now the run would have ended there | easier: it does what "always resumed" says |
| `Y10`, the runner | The line at 120 hours no longer mentions an exception | no difference |
| `Y11`, the repeats | The same mending for the log of the repeats; a finished repeat is neither lost nor flown again | easier, for the same reason |

As they will stand in the text ("crash rule 1" to "4" are the four parts of your rule 6; what stands between ⟦ and ⟧ needs your word):

**Rule 1**

> The same holds for a compiled plan in which arm A cannot reach a turned target (P-277) within the robot's own tolerance (0.01 mm, 0.001 degrees), found by the same gap check: the tour would break off there with an error. The next draw of the same seed takes its place; the reason is `target_out_of_reach`, counted on its own and towards the 5 % (P-300, rule 1; decided before any scored plan existed). Every report says how often it happened, 0 included. This raises the chance to pass: such a tour could not have passed.

**Rule 2**

> A program error after the first step is a failing record in a clean tour and in a fault tour alike: the run is then NOT PASSED, not INVALID (P-300, rule 2). Until 2026-12-30 the text of §7.3 and the program disagreed for fault tours, because such a record names no fault to compare with the registered one.

**Rule 3**

> A release whose parting of arm A's fingers was never seen has decided nothing; the record is NOT_CHECKABLE and fails (P-300, rule 3). It was seen in all 83 releases of round 4 and in every release of D45.

**Rule 4**

> Two programs judge the scored run: `verdict.py` with `criteria.py`, and `tools/verify_g4.py`, written apart from them (P-300, rule 4). `verdict.py` asks the second judge itself, in a process of its own, on the same files and against its own judgement of every tour, and writes both words and the checksums of all programs and record lists into its report. **PASS** only if both say PASS and agree on every tour: pass or fail, first failing criterion, all failing criteria (`verify_g4.py --compare`, exit 0). **If the second judge says NOT PASSED or INVALID, or differs on one single tour, the run is NOT PASSED.** If it gives no result (a file missing, records not committed), there is no verdict yet. **INVALID** is the word of `verdict.py`, which alone checks the re-runs (§7.6) and the rules of the list (§3.4); an end by our own program (§7.3) comes before it. Both judges are frozen: neither is changed for this run. If one of them is shown to be wrong, the report gives both readings and the cause, the result stays as it is, and what follows is a new decision of the user.
>
> The second judge `tools/verify_g4.py` and the write guard it loads from `tools/verify_g1.py` are frozen, too (P-300, rule 4).
>
> **What their agreement does not show:** both read the same stored measurements. Turn angle, drift, twist, slip and penetration are measured once, by the program that flies the tour; if that measuring is wrong, both judges are wrong together (§12 item 25).

**Rule 5:** in part 7.

**Rule 6, interruptions**

> - *Outside*: an out-of-memory kill of the worker or the runner while it held at most 1.5 GB of its own memory
> (resident plus swap), with other processes holding most of the memory; a `MemoryError` or a full disk while the
> recorder shows less than `min_free_mem_gb` available or under 1 GB free on the results' disk; a restart of WSL or
> of the machine, or a power loss (a new boot id in the recorder's file); and in every case no python crash line of
> the run (`segfault`, `traps:`, `general protection`, or WSL's `CaptureCrash … executable: …python…, signal: N`).
> The run is then **always** resumed, whatever has been recorded so far: there is no choice, so no result can influence it (crash rule 1). It uses up one of the **six starts**: a run that is still incomplete after the sixth is NOT PASSED. That number was taken over from G2 (P-129); no row sets it for the scored G4 run. ⟦NOT YET TOLD TO THE USER: rule 6 of P-300 says "always resumed" and names no limit; his word on the six starts; §5.6, §7.3 (three places) and §7.6 follow it⟧
>
> - *Inside*, whatever anyone writes down: a start that ended by a signal of its own program (exit 132 to 136, 139, 159: segmentation fault, abort and the like); a Python error that only our own code can raise, in a start, in the runner or in a re-run, also when it was one of three failed attempts to begin a tour. And by the evidence: a python crash line of the run, or the runner or the worker above 1.5 GB of its own memory when it was ended. **Inside wins:** if one of these is there, it does not matter that memory was short or the machine restarted as well. The run is then never resumed. Plainly: **one crash of our own program ends the scored run as NOT PASSED**, also after the last record and in a re-run after 30 good tours, where it was a resumable interruption before (crash rule 2). It comes before INVALID, whose causes stay listed. `verdict.py` finds it in the logs; what no file shows is stated with `--failed-by-rule "..."`. That verdict is final by itself and waits for no re-run. ⟦TO SETTLE D2: rule 6 says our program using too much memory counts as a crash. By the text here it does when the program is above 1.5 GB at the moment it is ended. A worker that grows above 1.5 GB and finishes its tour does not end the run; its memory stands in the record and is reported; the bound of 1.5 GB also stands in "Outside", in the rule for lost re-runs and in the paragraph on memory pressure⟧
>
> - *Can be either:* errors whose name does not tell whose fault they were (memory, disk, files, pipes, a broken worker, Ctrl-C), also while a tour is being loaded. They need the written cause with its evidence, like every other end.
>
> - *Not shown*: anything else, including Ctrl-C, a closed terminal and a kill by a person, which are never
> "outside". The run may be resumed after **one** such interruption **per run**, and the lost tour is marked "cause
> not shown" in the report. A second "not shown" interruption anywhere in the run applies crash rule 2: counted per run,
> not per tour, so that a fault of our own that comes and goes cannot hit different tours and still end in PASS (crash rule 3). Starts and re-runs count together.
>
> - **Every tour lost in flight is re-run once after the scored run** by §7.6's procedure and compared bit by bit
> with its record, besides 33000 and 33001 (crash rule 4).
>
> Inside (a crash line
> of the re-run's worker, or it above 1.5 GB): **G4 is not passed**, as for a crash of our own in the run.
>
> - **Written down before every resume and every further re-run:** one line in `scored_logs/INTERRUPTIONS.txt` for each start and each re-run that is not known to have ended well. The line begins with the name of the log and the time of the launch, so that it can never stand for another start: "start2.log 2027-01-31T12:00:00Z: outside | why, evidence"; for a re-run "rerun 4 TIME: ..."; for a line of `STARTS.txt` whose log is gone "STARTS 2 TIME: ...". The programs print the beginning to copy. **Known to have ended well** is only: exit 0; exit 3 after waiting for memory in vain; exit 2 (refused) before the run's own line. **PASS must be proven:** a start without its line in `STARTS.txt`, a log that is missing or has no last line, a cause that is not written down, a lost tour without an identical repeat: each of these is "not yet" (INCOMPLETE), never PASS and never silently NOT PASSED. The launcher asks the same function of `verdict.py` before every resume. What the file says of the cause is still the word of whoever wrote it; the evidence is what a second reader checks.
>
> A power cut in the middle of a line of `STARTS.txt` or `LEDGER.txt` is an interruption like any other: the torn piece is copied to `set_aside/`, cut off, and named in the next start's own line and in the verdict (P-300, rule 6). A last line that is whole and lacks only its line end is a line and counts. A finished line that does not parse stays INVALID (§7.4); there is no repair. The log of the re-runs, `SELFCHECK_RUNS.txt`, is mended the same way before the next re-run; a result that was written but not yet entered is entered, so that it can neither be lost nor drawn again (`selfcheck.py`).

**Rule 6, 120 hours**

> above the cap the line reads REPORT-AND-CONTINUE: the
> operator tells the user the hours used, never a per-tour result, and the run continues to 30 tours (and the §7.6
> re-runs), without an exception (P-300, rule 6); the runner does not stop itself.
