# Reading of the technical report up to P-267 and of the README patch

2026-12-26. Read: branch `g7-techreport-update` at `6ea31523` against `main` at `f7d2846d`. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
No MuJoCo, no simulation. Numbers of the aiming runs were worked out again from the report file (`8aed2970`); R5, the guarded compiler and the reader's figures were read at their sources.

## 1. Verdict

| Piece | Verdict |
|---|---|
| Technical report | **Change first:** two additions in 4.4.12, two corrections in 6.5. The rest is true and plain |
| `docs/G7_WHAT_IS_LEFT.md` | **Do not merge as it is.** It is of 2026-12-22 and says that the third pilot is still running |
| README patch | **Change first:** five wordings (section 6). It applies to `main` |
| Private data | **None found** in the added lines |

## 2. Aiming (4.4.12)

`FACT`: every number I worked out again is right: G 0.49, -0.11 without the three largest, 0.38 to 0.59, all 13 pairs, 8 smaller and 5 larger, no hard stop, no foreign contact.
NOT DECIDED is stated plainly: in the heading, in bold, with the failed condition and the five worse turns marked. The origin of the angle stands at the top, in the approved words.

**Missing, medium.** The design page (`e64d63f1`, section 6) lists four values that are "always reported with the result". The report gives only the last one. Left out is what a reader needs most: with the angle the cube lay **more** crooked before the turn. Replace the bullet "The cube does not lie straighter" by:

> - **The cube does not lie straighter; a part of the movement is only shifted from the turn into the handoff before it.** Mean square in the record and with the angle: before the turn 0.37 and 0.51 deg², in the turn 0.82 and 0.40, after the turn 0.57 and 0.30, in arm B's hand after the next handoff 0.84 and 0.82 (12 half turns). This helps the quantity that G4 counts, the twist in the turn, and nothing else.

**"What this does not show" is not quite enough, medium.** Add two bullets:

> - Only 13 of PR3's 20 half turns were tried, picked by computing time. Quarter turns, two-layer grips and several aims in one tour were not tried. False stops of the release check (4.4.9) are not touched.
> - The numbers come from the simulation's truth, and the aim is made for the very quantity that is scored. A strict reader may call that tuning.

**Small.** End "In short" with: "Five of the 13 twisted more than before, and the 95 % range of the gain includes none."

## 3. R5 (6.6, 4.5)

**Complete.** Everything that P-249 and P-252 require is there: R1 not passed, d5 the third development after it, poses checked beforehand, six replaced, 32 of 32 pictures identical, a pass expected in 9 of 10 cases, d3's refusal although the cameras were within 0.22 mm, one run, no rate, S1 not passed, the program fault. The values agree with both result files. That the 1 mm line was dropped after R1 stands in the part on d5. No change.

## 4. G6 compiler and gap check

- **4.6: right.** One plan, same input, same plan; nothing about a solve. No change.
- **6.5, two corrections, small:**
  - "3,974 paths, each counted at both grip depths" is not right: turns and some other paths have no grip depth. Write "3,974 paths, most of them counted at both grip depths".
  - "A method without MuJoCo gave the same smallest gaps" is wider than what I did. Write "A method without MuJoCo gave the same smallest gaps **to the table, to the stand and between the arms, for arm A's transits and carries**; an arm to itself, arm to cube and the paths of arm B were not calculated a second time".
- **The withdrawn inference is described correctly.** Better with "(recorded every 5 ms)" behind "0.0 N in all 12,000 samples".

## 5. Should the P-248 disclosure and the forecast be public?

`PROPOSAL`: **yes, both.**
- The disclosure is a breach of our own procedure. It is in the public log, and a report that is silent about it would look worse than one line.
- The forecast is worth something only if it is public **before** the result. It is marked as guesses. Keep it there when the result comes, whatever it says.

## 6. README patch

**The two figures are right** (`FACT`, D47 README, step 14, lines 1034 and 1037): 25 of 78 with one view, 63 of 66 with two. The description needs a correction: these are **development states**, on which the reader was improved, not test states. And the 78 are 26 states, not 22.

| Now | Better |
|---|---|
| "On 22 test states with realistic noise, two camera views combined read 63 of 66 cases (three noise draws of each state); one view mostly answers "unknown" (25 of 78 cases read), and with harsher noise nothing was read." | "On the simulated states used to develop it, with realistic noise, two camera views combined read 63 of 66 cases (22 states, three noise draws each); one view mostly answers "unknown" (25 of 78 cases read, 26 states). With harsher noise nothing was read. New states have not been tried with this version." |
| "The plan compiler has run once inside its safety layer and made one stored six-turn plan again exactly, after a first start that failed" | "Inside its safety layer the plan compiler has made one stored six-turn plan again exactly; its first start there had failed" (it ran there three times) |
| "On 13 recorded half turns the twist became smaller in 8 and larger in 5. Without the three largest turns the twist grew, so one of the four conditions fixed beforehand was not met." | "On 13 recorded half turns the twist became smaller in 8 and larger in 5. The range of the gain includes none. Without the three largest turns the twist grew, so one of the four conditions fixed beforehand was not met." |
| "an attempt to make turns twist the cube less is not decided" (headline) | "a first attempt to make turns twist the cube less ended undecided" |
| "about 23 % for a false drop stop (P-227, estimates)" | "about 23 % for a false drop stop (0 to 53 % fits the data; P-227, estimates)", as is done now for the other risk |

Otherwise the patch is not more hopeful than the log. It names the failed test, the exception, and what is not approved.

## 7. What becomes wrong when the aiming tours start

Nothing in the report says that they have not started, so nothing becomes false within hours. These sentences age first:

| Where | Now | Stays true until there is a result |
|---|---|---|
| README, "Next" | "the same aiming on ten new tours, as development and not as a practice round (P-260)" | "**Under way since 2026-12-26:** the same aiming on ten new tours, as development and not as a practice round (P-260). No result is stated here yet." |
| README, table of phases | "is not decided (P-256) and goes on with ten new tours (P-260)" | "ended undecided on recorded turns (P-256); a test on ten new tours was approved on 2026-12-26 (P-260)" |
| Report, table in 4.4.12, step 3 | "ten new tours, approved" | "ten new tours, approved on 2026-12-26; no result in this version" |
| Report, 4.5 and 6.6, R6 "not run" | true today, open to change any day | "not run (state of P-267)" |

And one line at the top of the report: "Words like *now*, *open* and *not run* describe the state after row P-267, 2026-12-26."

## 8. Public or private

- `FACT`: I searched all 3,071 added lines for names, mail addresses, local paths, names of other projects, paper text and marks of authorship by an assistant, and read the new parts. Nothing private was found. "Another project" stays without a name. The lines about the paper were taken out by this update; that is right.
- One program and its output quote a row of the log with the product name of the assistant program (`verify_rows_p229_p267_2026-12-26.py`, row P-245). This is not a mark of authorship and already stands in the log. `PROPOSAL`: look for "ended after 19 minutes" only.
- That reviews were made by AI assistants is said in several places. That is a disclosure and should stay.
- `FACT`: the branch is already on the public server. Merging makes it visible, but not public for the first time.

**`docs/G7_WHAT_IS_LEFT.md`:** "Now, while the third pilot runs", "keep one of the four prepared texts", "G5's camera calibration does not work yet". All overtaken. Either leave the file out and drop the sentence in 4.7 that points to it, or put this on top:

> **State of 2026-12-22, kept as written.** The third pilot has ended since (accepted under an exception, P-223), one calibration test was passed once (P-249), and the final G4 test is not being prepared now (P-257). The current order is in the technical report, 4.4.10.

I would leave it out. It is a list of tasks for the owner, not a page for readers.

## 9. Not checked

- The older parts of the report (before 2026-12-24), beyond the search for private data.
- The 95 % ranges and the slope of the aiming result, which were read and not worked out again.
- The number checker was read in part and not run. It looks for exact words, so it must be adapted and run once more after these changes.
