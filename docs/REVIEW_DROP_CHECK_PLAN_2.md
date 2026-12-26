# Drop check, second look: reading rule, plan version 2, patch draft (D65)

2026-12-26. Read: branch `g4-drop-check-plan` at `2a8cbecb`, `experiments/D65_drop_check_plan`; P-269 on `main`; the aiming programs at `73c70220`, by reading only. First reading: `docs/REVIEW_DROP_CHECK_PLAN.md` (`c6523dca`). Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
MuJoCo was blocked. Nothing of the running aiming test was opened. All 37 tests of the folder pass.

## 1. Verdict

| Piece | Verdict |
|---|---|
| **Reading rule and program** (`471b97c9240b8f46`, P-269) | **May stay. No change of the program and no new row are needed.** One sentence belongs beside the result (section 2) |
| **Plan version 2** | My points are settled. **One table must change:** the column "with the ten fault tours" leaves out the twist in those tours (section 3) |
| **Patch draft** | The eight lines are **right**. **One statement about the judge is wrong** (section 4) |
| **Questions A and B** | **May be asked now** (section 5) |

## 2. Reading rule and program

**The program does what the rule says.** Checked by reading, and by a made-up run folder built from the ten tours of round 3:

| Question | Result |
|---|---|
| Files | right names and form: `d<six digits>`, `.ok`, `SEALED_tour.json`, `.trace.npz`, `.signals.npz`, as `save_main` writes them |
| Main line only | yes. Broken copy files beside it were never touched. The copies are written under other names |
| Too early? | no. It opens only `REPORT.json` before the checks. With STOP, "not complete", no committed report, or a wrong number of tours it stops |
| Words | the open words are exactly those that the aiming program can give. The look after five tours gives DOES NOT HELP, which is covered |
| Decisions | for all 122 releases of rounds 2 and 3 the same decision at the same look as in the robot's own log |
| Chances | equal to my own program within 1e-9 for all 140 releases |
| Early end | tried on two tours of D10 that ended early: works |
| "Held" | right: both fingertips of arm B, from the start of the release to the end of the next phase |
| Finding the committed report | works with `--git-dir` from Linux; Windows line ends do no harm |

**One limit has to be said with every "HOLDS" (medium, wording only).** The rule also asks whether a way would report a **lost** cube too late. That part can hardly ever speak: a lost or dropped cube is a STOP of the aiming test, unless the copy shows the same, and then nothing is opened. So write beside the result:
> "This says something about false alarms at a held cube only. Tours in which a cube was lost end the aiming test and are not read here."

This can stand in the page and in the later report. The program need not change.

**Tiny, no change needed:** if arm A's fingers part less than 0.15 s before the end of a release, the program counts a sure stop, while the robot decides nothing. In all 140 releases 1.3 s or more were left.

## 3. Plan version 2

**The author's two corrections are right.**
- Without s28166, handoff 13, the risk goes from 4.0 to 21.7 % at 1.25 times. My sentence "the whole jump comes from one release" was too strong.
- The robot acts 1.32 to 2.23 s after arm A's fingers part. My "about 3 s" was wrong.

**The table in section 7: the calculation is right, the second column is not complete (medium).** I get the page's numbers. But that column adds the ten fault tours **only for the false alarm**. The turns before the fault are judged there too (P-187 #9 a), so a twist above 2.0 degrees fails such a tour as well. Counted in the same way, as four full tours:

| Way | 20 clean tours | Page, with fault tours | **Both dangers with fault tours** |
|---|---|---|---|
| today's robot | 0.38 | 0.36 | **0.32** |
| one false alarm allowed | 0.49 | 0.46 | **0.40** |
| way 4 alone, own round | 0.33 | 0.32 | **0.28** |
| aiming, check as it is | 0.54 | 0.51 | **0.48** |
| aiming and way 4 | 0.65 | 0.63 | **0.60** |

Without the way back the aiming rows read 0.46 and 0.59. Way 4 without a round reads about 0.41, not 0.47. In section 8, "0.36 against 0.46" and "ten points" become "0.32 against 0.40" and "eight points".
**No recommendation changes:** the order of the ways stays, and a round for the check alone still loses. The figures remain rough; they rest on "one in two" for the twist, where 15 to 80 % fits.

Everything else from my first reading is worked in correctly: 23 and 27 %, 7 hours, "not a rate" and 18 %, the three rows for D45, "not blocked is no evidence", the new row "not separable".

## 4. Patch draft

| Question of the draft | Answer |
|---|---|
| Place of the five lines | right: after the look is decided, before it is written down and before the 0.6 s limit |
| Is the limit reached in every case? | **Yes.** "Look again" from the new part goes through the same limit as before. If the release ends earlier, the old rule for that case says "drop" |
| `present_rule` | right in every order. Up to the first answer that is not "look again", both rules see the same looks. If it is missing, every look was rising or reversed, and both rules end the same way |
| Band | the same numbers as the grasp check, read at the same instant |
| Fit with the nine aiming lines | yes, in either order (tests); no line of one touches the other |
| Watch of P-184, motion, noise | untouched |

**Wrong (medium): "Today's judge refuses such a release ... nobody can switch the change on unnoticed."** `FACT`, by reading `criteria.py` (`thresholds_in_force`): the judge checks only the settings it knows. It does not notice the additional entry `A7d_fingers`. It refuses only a tour in which the new part has really **waited**. A tour flown with the switch on, but without such a wait, passes today's judge silently. That would be about 88 of 100 rounds. Change the text, and demand in the judge:
1. `A7d_fingers` must have exactly the registered value, also when it is missing;
2. an unknown entry in `online_rules` is a refusal.

**Small:** a look that waited because of the fingers is written down as "recheck", like a rising load. The judge can work out the difference from load, slope and width; it should do so and compare with `fingers_waited`.

**What the proof runs would have to show (`PROPOSAL`):**

| Run | Must show |
|---|---|
| switches off | trace, signals and record equal to a round 3 tour, bit for bit |
| both on, no wait | trace and signals equal bit for bit; in the record only `present_rule` and the named switch are new |
| both on, noise chosen for a stop of the present rule | `present_rule` says "drop", the new rule waited at least once and said "ok" within 0.6 s, both fingertips of arm B pressed all the time, **and the next handoff succeeds**. The tour may end there |
| the fault tour with the early release, switch on (due anyway before the freeze) | the drop is noticed at the same look as by the present rule |
| the changed judges, without simulation | accept the third run; refuse it if the switch entry, the width or the number of waits is altered |

The page has the first three. The fourth and fifth cost no extra machine time and should be named.

## 5. The questions

**A, order of D45: may be asked now, as it stands.** True, short, and good for every way. The new row must name P-201 (3), P-210 (3) and P-212 (6).

**B, what counts as a drop: may be asked now, in the same message, as a question of its own.** The scorer accepts only the user's own approval, given before the first trial. One fact should be added, because it is the strongest objection:

> One thing must be settled before it starts: the test's approved rules call some real falls "unclear", among them three of the six we know. May a cube also count as dropped if nothing holds it for a tenth of a second and it is more than 5 mm lower than when the release began? I recommend yes. It finds all six known falls, but we made the rule after looking at them. It can count for us or against us.

**C and D: not now.** The words are good. In D nothing depends on the table of section 3.

## 6. Not checked

- The program on a real aiming file; none may be opened.
- The changes outside the draft (judge, second scorer, their tests), because none is written.
- The guesses behind the table: 55 % for aiming, 5 % false alarms left with way 4, the shape of the twist's tail.
- Hours.
