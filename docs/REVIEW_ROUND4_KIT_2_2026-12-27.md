# Second look at the kit for G4 practice round 4

2026-12-27. Read: `60be1360` on `g4-round4-kit`, all changes after `a9b3f806`. First look: `REVIEW_ROUND4_KIT_2026-12-27.md`. UNSCORED, no simulation, MuJoCo blocked. Own programs in `docs/review_round4_kit_2_2026-12-27/` (`test_second.py` belongs beside `test_kit.py` in a clone).
Tests in my own clone: the author's quick tests of kit and judges passed (70); his long ones (`whole_way`) I did not repeat, I ran nine of my own instead.

## Answer to the question

**No, `FOR_THE_USER_ROUND4.md` may not go out as it stands. Three changes of words, below. After them, yes.** The error under H does not have to be repaired before the user reads the page, but before the first tour.

## A to H

| | Word | |
|---|---|---|
| A | **SETTLED** | the false alarm of D10 is told in both texts, 7 of 208 |
| B | **SETTLED**, two small points | tried: see below |
| C | **SETTLED** | P-201 (3) with P-218 and P-188 (O-2) are listed, the user is asked. One sentence about it is not right (change 1) |
| D | **SETTLED** | six starts, weak evidence, 26 %, the two words: all there |
| E | **SETTLED** | tried: both of my cases, and a start refused by the runner in between, end in PASS |
| F | **SETTLED**, one small point | tried on step 3's real record |
| G | **SETTLED** | the gap is named; a test compares angles and turned targets of all ten tours to the last digit, nine of 27 at +x |
| **H** | **NOT SETTLED** | the rule is good, but it cannot work on this computer |

## H: the kernel counts processes differently from the launcher

`FACT`, tried here: a small process of mine that broke off on purpose had the number **544253** in Linux; the kernel's line about the same process said **3684**. The Ubuntu under Windows has its own numbering (`/proc/self/ns/pid` is not the first one), and the kernel writes the numbers of the outer one.
`starts.py` compares exactly these two (`pids<k>.txt` with "Killed process N"). So:
- A kill of **our own** worker for memory, the accident of round 3, is **never** recognised. It is called "not known". The first one allows another start; **a second one in the same tour ends the round.** Without the check it would be allowed up to six starts.
- A number of a foreign process can by chance be one of ours. Then a crash of ours counts as "from outside". Unlikely, but possible.
- The dry run cannot see it: there the stand-in writes our own number into the made-up kernel line.

`PROPOSAL`: note for each process its name and its size (`VmSize`) every 5 seconds as well, and compare these with "Killed process N (name) total-vm:..." of the same start. That is how V8 was read in round 3. Or change the rule so that it does not need the number, and say so. A test with a real kernel line is needed, for example with the harmless program `process_number.sh`.

What I tried with made-up lines works as written:

| Case | Causes | End |
|---|---|---|
| ours, four times in one tour | from outside, four times | all tours flown |
| another process, once | not known | goes on |
| no line, once | from inside | goes on |
| no line, once each in two tours | from inside, twice | goes on |
| another process, then no line, same tour | not known, from inside | INCOMPLETE |
| power cut in the middle of a tour | restart | PASS |

## B: can anybody get rid of a round that looks bad?

| Tried | Word |
|---|---|
| failed tour, crash, not started again, then `--end` | FAIL |
| failed tour in the last of six starts, then a kill | FAIL |
| first tour failed, given up at the planned stop, record without a line in the ledger | FAIL |

**With `--end` or "not known": no.** A finished tour that failed decides, and the tours give the same numbers every time. An unfinished tour shows nothing that could be avoided. Two gaps remain, both small:
1. **Doing nothing.** If nobody starts again and nobody says `--end`, `after_round.sh` refuses ("the round has not ended"), and the round never gets a word. The rule needs a day: for example, "not started again within 7 days: the coordinator writes `--end`". The row "the ten tours have been started" must stand in the log on GitHub **before** the start, as planned (P-⟦e⟧).
2. **One judge fails a finished tour, the other does not, and the round breaks off:** the word is INCOMPLETE, and nothing in the reading names the tour or the disagreement (`reading.py`, tried in both directions). By section 3 the user has to decide then. It should say UNDECIDABLE, or at least name the tour.

## F: what `judges_say` lets pass

Alone it lets pass: t16 with 3.9 instead of 2.12 degrees, a further missed detection, a missing log of the turns. All three are caught by the comparison with step 3's record (read). Release 11 to 17 with a wrong answer: the first judge's lines are waved through, because "A7d k=1" also fits "k=11"; the second judge refuses, so it is still DIFFERENT. Better: "A7d k=1 " with the space or colon.
**One real fault passes both:** if way 4 said "ok" at its second look **without** a load, neither `compare` nor `judges_say` would object (my record: second look 0.0 N, "ok"). Add to `compare`: the second look has at least 0.11 N and the decision "ok".

## Later points of the first look

Settled: 13 (the list's name counts now), 15 (an "ok" after 0.6 s is refused by both), 16 (both programs ask for committed files), 17 (named in the result and in the rules). 14: the forecast's miss is reported; no judge can do more. Of my 24 altered records no new one passes both judges.
**Broken by the fixes: nothing found.** The other project's processes are no longer an obstacle; a process of this project still is (read; the author's test covers it).

## Exact words for the user's page

1. **Question 1.** Not right: "You allowed that for round 3 only." The aiming tests ran beside the other project too, with the user's yes (P-243, P-260). Say:
   > "For a practice round you have allowed that once, for round 3."
2. **"The computer breaks off".** The rule also counts breaks whose cause is not known, not only crashes. Instead of "After that, or after two crashes in the same tour, the round is "incomplete": not passed, the hours are lost." say:
   > "After that, or after two breaks in the same tour that did not clearly come from outside my program, the round is "incomplete": not passed, the hours are lost."
3. **Question 2** asks for a yes to words that are not on the page. The user was promised the exact wording (P-277). Say:
   > "2. After a pass I would write: 'G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours. A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. [the sentence under 1 above] A real robot would have to measure these angles itself; that has not been shown.' This is for the scored test, not for this round. Is that right?"

Good to have, not needed: "The first test run shows a difference **from the earlier flight that it repeats**".

## Before proof run A, before the first tour

Before proof run A: the second look in `compare` (F). Before the first tour: H; the day for giving up and the disagreeing judges (B). None of them touches the robot program, so proof run A would stay valid.

## Not checked

A real kill for memory. The new gap program on real shapes. The author's long tests on `60be1360`. No user answer is claimed.

---

# Last short look before the start, 2026-12-27 (`371a3d5c`)

**May proof run A start? Yes. May the ten tours start after it? Yes,** if run A says EQUAL and plans and gaps are in order.
This is a reader's word. The user's yes is P-281 to P-283 on `main` (`293b5820`).

| Letter | Word | Why |
|---|---|---|
| H | **SETTLED** | A kill is now ours by name, size within 0.5 % and time within 30 s; process numbers are no longer used, which answers my finding. The lines quoted from round 3 have the form that the program reads: our worker 1,153,344 kB, the nearest other 1,165,072 kB (1.0 % more). In doubt the word is "not known", never "ours". Tried with made-up lines that carry a foreign number: four kills of ours in one tour go on to the end; a foreign one, then none, ends the round; a power cut passes. **Not tried: a real kill.** If the sizes did not agree, a second kill in the same tour would end the round: the careful side |
| B | **SETTLED** | After 7 days of silence the program writes INCOMPLETE; a tour that failed before still makes it FAIL (read, and the author's test). If only one judge fails a tour, the word is UNDECIDABLE in both directions, also after a break, and the tour is named (tried) |
| F | **SETTLED** | "ok" at the second look without 0.11 N is now DIFFERENT; release 11 is no longer taken for release 1 (tried) |

**Nothing else has changed** (`FACT`, compared with `60be1360`): robot program, table (`d2afdcef`), both judges, runner, report and the three gap-measuring programs are the same, file by file. So no verdict can have changed; the author's test on D10, PR2 and PR3 passes again. Of main, the branch lacks only the three log rows. Quick tests: 71 passed. Of the long ones I ran only my own.

**Later fixes are allowed between run A and the first tour, not after it.** Run A's result is bound to the checksums of the robot program only. A fix in kit, report or rules keeps it valid. A fix in the robot program does not. A fix in a judge does keep it, although run A also tests the judges: then let them read run A's record again (`proof_run_a.py`, `judges_say`). After the first start every other commit is refused.

## P-281 compared with `DESIGN_ROUND4.md`

No contradiction. These things are in the rules and not in P-281's words:
1. **The 7 days.** P-281 says only "a day for giving up". The number belongs in the row of the start.
2. **An exception to "closer than 5 mm":** arm B's open fingertip passes the cube at 2.2 mm in every plan and does not stop the work. The user's page does not say so either. One sentence to him is enough.
3. The work also stops if a path could not be measured, or if robot and table, stand or cube come too close, not only the arms. Stricter than told.
4. One failed tour makes the round FAIL even if it breaks off (it is on the user's page); if the judges disagree, the user decides (it is not on his page).
5. A start that never reached the runner does not count among the six.
6. P-281 says "38 % less twist". Measured was the **mean square** of the twist; the twist itself is about 21 % smaller. The user's page had it right.
7. P-198 (drop check) and P-211 (a) ("controller unchanged") also change. They stand in the claim page's list, but no row on `main` names them yet.
8. Rules and claim page still say "NOT APPROVED" at the top. To be put right in the commit that is named in the row of the start.

None of these stops run A. Points 1, 2, 7 and 8 should be done before the first tour; they are words, no program.
