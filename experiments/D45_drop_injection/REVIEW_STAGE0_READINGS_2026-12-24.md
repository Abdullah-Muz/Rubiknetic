# Independent review of the D45 stage-0 readings and their scorer (`6815ee04`)

2026-12-24. UNSCORED. The reviewer wrote neither. D45 has not run and nobody has a result. No simulation; all records were only read. Nothing here records a decision of the user.
Tests: `tests/test_d45_review_readings.py`. Own calculation, no shared code: `review_recompute.py`.

**Verdict: NOT READY to run D45 against this page yet.** The scorer's calculations are right. The page has two readings that could be used in somebody's favour (H1, H2) and five unclear outcomes. All can be closed by changes to the page and the scorer. The 20 trials themselves need no change.

## Findings

| No. | Severity | Finding | Where | Repair (`PROPOSAL`) |
|---|---|---|---|---|
| **H1** | High | **R7 cannot fail.** `FACT` (tested with 3,000 random cases): a real drop needs 0.1 s without B's support; "B held the cube with both fingers throughout" needs support at every sample of the same time. No trial can be both. Still the page would say "the wording held on these", as if choice C had passed a test. The author's own test of "TEST FAILS" uses a hand-made result that no trial can produce | page §4 R7, §5; `score_options.py:369-373` | say: "D45 says nothing about C's wording; it is true by definition". What could hurt C is a cube that B holds but that has moved: report these trials against C, with their distance |
| **H2** | High | The added height rule can turn "says nothing" into **"adequate"**, and only the reading **with** the rule is printed. `FACT` (tested): five drops that brush A's pads once are all "unclassified" under the approved labels, and the scorer says ADEQUATE. The page says both labels are printed; it does not say that the readings may differ | page §2; `score_options.py:334-375` | print R1 to R7 twice, under the approved labels and with the rule. If they differ, the less favourable one counts |
| **M1** | Medium | A likely outcome is missing: the cube falls onto B's lower finger, the check says "ok", then B closes and grips it, too low. `FACT` (tested): the scorer calls it a drop that nothing stopped, so UNSAFE. The page does not name the case; afterwards one could say "B caught it, so no drop" | page §2, §5 | add the row. It should count as a missed drop: G4 asks for a stop in this fault |
| **M2** | Medium | There is one overall word for different kinds of drop. `FACT` (tested): five A/D drops stopped in time plus one lost cube with B closed, which `DESIGN.md` expects, gives UNSAFE. One side will quote the word, the other "only for that kind" | page §4; `score_options.py:341-352` | one reading each for A/D and C0; no overall word |
| **M3** | Medium | Page and scorer disagree on two-layer trials. §1 says that the numbers count c1 trials; §6 counts a two-layer **miss** for R1; nothing is said about a two-layer **late** stop. The scorer says TOO SLOW because of it (tested). R5 counts both kinds | page §1, §4, §6 (2); `score_options.py:341-354` | judge one-layer trials; list two-layer ones beside them, for R1, R2 and R5 alike |
| **M4** | Medium | `FACT` (tested): a trial that broke off by itself (harness error, numerical failure) or was stopped for a reason the scorer does not know counts as "nothing stopped the drop", so UNSAFE. Folders of unfinished trials are only listed. The page does not mention either | `score_options.py:304-321`, `:425` | two more outcomes: "trial broke off: no reading" and "stopped for another reason: named, no reading" |
| **M5** | Medium | "Resting" and "clear" differ only by 0.1 s of **unbroken** finger contact. `FACT` (tested): the same cube, stopped by the watch at the same moment, is "adequate" if its contact is steady and "unsafe" if it trembles, because R1 calls every clear drop that the check passes unsafe, even if the watch stops it in time | page §4 R1 against R5 | R1: only drops that **nothing** stops. A drop that the check passes and the watch stops in time belongs to R5, whatever its label |
| **M6** | Medium | Three of the six other forms (S = 2.0, 1.5, 1.0) are the present rule with another limit. To print for each "blocked" or "not blocked" on D45's trials and to choose one afterwards would be a choice of the limit with D45's help, which P-201 (2) excludes. The page says "not a reason to choose it", but does not forbid the choice | page §4 R6, §8 | name **one** form of B before the run, or write: "after D45 no value of S is chosen on these trials" |
| **L1** | Low | "Adequate" needs 5 one-layer drops. Only **five** A/D trials are one-layer, so all five must give a usable drop, or C0 must add some, of another kind. "Says nothing" is the most likely result; the page should say so first | page §3, §4 R3 | one sentence |
| **L2** | Low | R5 with few drops: 3 of 3 past the check gives "no sign" | page §4 R5 | "with fewer than 4 A/D drops: says nothing" |
| **L3** | Low | If the check stops the robot while the cube still lies on the finger, no last contact exists. Here that "says nothing" and also blocks R3; in a scored fault tour G4 would call the same tour failed (`criteria.py`, "NOT_CHECKABLE") | page §4 R4 | say so in the page |
| **L4** | Low | "The finished trials are read as they are" allows stopping after a good row of trials | page §5, last row | R3 only if all 20 trials ran, or if the launcher's own stop rule ended the series |

## The questions

**1. The height rule.** `FACT`:
- It cannot call a cube "held", and it never changes an approved label; it only adds drops where the approved rules say "unclear".
- It cannot call a cube a drop that B grips all the time (tested). It asks for 0.1 s without a supporting gripper and more than 5 mm of fall.
- It uses fingertip forces and height only, not the wrist force, the apertures or a decision (read). So it is independent of the check it judges.
- My own version finds 6 of 6 known drops and 0 of 189 recorded normal releases (D10 33, PR2 74, PR3 82; the author's 186 leaves out three that the old rule had stopped).

Its weakness is its origin: 5 mm and 0.1 s come from the approved rules, but the change of the reference height was made on the same six drops. It has no independent test.
**Approval:** P-201 (2) names the labels of `DESIGN.md` §3 "as the pre-stated scoring". A new way to become a "real drop" changes that scoring. `INFERENCE`: it needs a row of its own before the run. Because it can turn "says nothing" into "adequate", I would put it to the user and not settle it under the general approval. With H2
repaired, D45 could also run without that row: the approved reading would count, the other would be shown beside it.

**2. The numbers.** The percentages are right (recalculated: 0.5 to 39 %, 55 %, 74 %, 19 %, 22 to 78 %, 75 %, 85 %). 1, 0.2 s and 5 are reasonable. Combinations tried: H1, H2, M1 to M5, L2 and L3 above; every other combination I built gave what the page says.

**3. The scorer.** `FACT`: same answers and times as my own calculation for all six drops, to the sample: 0.020, 0.095, 0.075, -1.745 and -0.050 s; 28143 passes the check and the watch stops it at 0.040 s (the scorer's value, not recalculated). It reads the 0.2 s as G4 does: from the first sample at which all four fingertips stay below
0.05 N for 0.1 s, searched from the first moment without support; a stop before that is in time.

**4. "One more look only where the present rule stops".** `FACT`: with my own program all 82 PR3 and 40 PR2 one-layer releases read "ok", at the recorded time, and the same with one more look; also PR2's 34 two-layer releases. The code supports the reason (`seq_tour.py` at `49cac47f`: the check draws nothing at random, commands nothing,
and its result is used after the release phase). What is not proven is stated plainly: no program with the change exists, the new part was never used, and P-210 (2) voids PR3 after any change of that file. One addition: with one more look, two of the five drops that the check itself stops come at 0.245 and 0.225 s, over the limit.
So R6 will block this form as soon as one cube falls clear just as the pads part. That is known already and should not look like a finding of D45.

**5. Tuning.** The limits 0.11 N and 2.5 N/s are not fitted anywhere. The open door is M6.

## Tests, exact counts

One process at a time, `nice -n 15`, at least 10,254 MB available. Mine: 8 passed, 9 expected failures. The author's: scorer 31, `test_d45_inject.py` 125 (2 skipped). **Together 164 passed, 9 expected failures, 2 skipped, 0 failed.**

## Not checked

The simulation side of D45, its launcher and the first comparison run; real D45 folders (none exist); the exact chances under new sensor noise; the 23 % estimate; `RELEASE_CHECK_RISK` beyond the drops and releases above.

---

# Closing check of revision 2 (`a651eda2..fc218cfd`), 2026-12-24

D45 has not started. Nothing here records a decision of the user. Tests: `tests/test_d45_review_readings_2.py`.

**Verdict: READY to run D45 against this page.** No open point can make the present check look better in the A/D trials than it is. Three small points (N1 to N3) are best settled **before** the start: each needs a sentence or a line, and after the first result the same change would be "post hoc".

## Open points

| No. | Severity | Finding | Repair (`PROPOSAL`) |
|---|---|---|---|
| **N1** | Medium | The approved labels count, not the less favourable column, as I had asked in H2. `FACT` (tested): four A/D drops stopped in time and one missed drop that the approved labels call "unclear" give "says nothing" in the counted column and UNSAFE beside it, marked DIFFERS. In C0 even ADEQUATE can stand beside UNSAFE. For A/D "adequate" cannot, because it needs all five one-layer trials | one sentence and one line: "adequate and says nothing never stand alone if the other column says UNSAFE or TOO SLOW; the report names that drop first". This lets nothing pass, so it does not need the answer about the height rule |
| **N2** | Low | The one pair of readings that pull apart: four drops that **neither** the check nor the watch stopped give UNSAFE and also NEEDS THE WATCH (tested). Somebody could quote only the second | if one of these drops was not stopped at all: "the watch does not catch this kind either" |
| **N3** | Low | A trial in which the audit found a forbidden write to the simulation (`audit_violations`) is read like any other (tested). The launcher stops the series on it, the scorer says nothing | add it to "broke off" |

## The questions

**1. Earlier findings**

| Point | Closed? | Case |
|---|---|---|
| H1 | yes | the test now fails on a trial that can be produced; it never confirms C |
| H2 | yes, both columns are printed; rest: N1 | five brushing drops: "says nothing" counts, "adequate" stands beside, marked |
| M1 | yes | cube caught by B later: missed drop, UNSAFE |
| M2 | yes | five good A/D drops and one lost C0 cube: two readings, no overall word |
| M3 | yes | five bad two-layer trials change nothing and are listed |
| M4 | yes; rest: N3 | harness error, numerical failure, other stop: named, never unsafe |
| M5 | yes | steady and trembling contact give the same readings |
| M6 | yes | the three values of S are one form; no choice after D45 |
| L1 to L4 | yes | first lines of the page; "fewer than 4 drops"; the G4 failure is named; no "adequate" for a series that was broken off or has no first comparison run |

**2. Choice C.** Yes, a scorer would have this evidence: a stopped tour is recorded for 1 s after the stop (`seq_tour.py`, "settle 1 s"), with the fingertip forces. The test can fail: B holds for 1.1 s after the release and then loses the cube gives FAILS; a loss after 0.9 s does not, because the evidence would show it (both tested).
It cannot give a "pass", only "says nothing", and the page claims no more. One difference should be known: in D45's single trials arm A moves away after the release; in a stopped tour it stands still. A late loss in D45 may therefore be one that a stopped tour would not have.

**3. The new number.** The reason is stated, and so is that the sign gets easier to reach. In practice it means 2 of 4 or 2 of 5 (before: 4). It favours neither B nor C; it is stricter towards the present check. One thing is not said: `DESIGN.md` counts a third of the **trials**, the page a third of the **drops**.

**4. The combinations.** I read the tables from the page with my own small reader: 118 combinations, exactly one row for each, the same reading as the scorer. Contradicting pair: only N2.

**5. My tests.** No condition was weakened. The author changed the way to the readings and added stricter conditions; the case for L2 now asks for "too few", as I had proposed.

**6. The question to the user.** Clear about what happens without an answer. For somebody who has not read the page two things are missing: one sentence on what D45 is (the robot drops the cube on purpose; the page fixes what counts as a drop), and what a "no" costs: a missed drop of this kind would then not count as missed.
The objection is the strongest one, and it is stated fairly. The other side of it is missing: the same rule can also turn "says nothing" into **"unsafe"**. So it does not only help the present check.

## Tests, exact counts

One process at a time, `nice -n 15`, at least 11,149 MB available. New cases: 12 passed, 3 expected failures (N1 to N3). With my first file, the author's scorer tests and `test_d45_inject.py` together: **202 passed, 3 expected failures, 2 skipped, 0 failed.**

## Not checked

Real D45 folders (none exist), the launcher, the simulation side, the chances under new noise, and the recorded drops again (the check itself was not changed).

---

# Last check before the start: revisions 3 and 4 (`6ce78122..7d7becc3`), 2026-12-24

D45 has not started. No answer of the user is recorded here. Tests: `tests/test_d45_review_switch.py`.

**Verdict: READY to run D45 after the user's answers, from the ordinary checkout on `main`.** No open point needs a change of the page or the scorer.

**1. N1 to N3: closed** (tested). The tables hold 158 combinations: read from the page with my own reader, each meets exactly one row, with the scorer's reading. I also built every possible set of one to five one-layer A/D trials: no two readings contradict each other, and every missed or late drop is named first.

**2. The switch.** I found no way in which it accepts what it should refuse, apart from the two small points below.

| Attempt | Result |
|---|---|
| no row, unfilled row, P-214 row, row twice, other words | refused |
| row added after the first trial, or after the first comparison run | refused |
| row edited later, even only in the working copy | refused |
| scored on a branch without the row | refused |
| trials at different commits, all with the same row | accepted, rightly |
| git missing, or a trial without its commit | no reading; without git the program ends with a plain Python error |

- **S1, Low** (`FACT`, `inject.py:939`): a trial notes its commit when it **ends**, not when it begins. A row committed while the very first run is still going would count. Nobody knows a result then. Avoid it by committing the row before the launch, as the plan says; `logs/HEAD_at_launch.txt` shows it.
- **S2, Low** (`FACT`, tested): a row that stands only on a side branch counts if the trials run and are scored on that branch. The scorer does not ask for `main`. Run D45 from `main`.
- **An honest "yes"** is not blocked in the planned way: the scorer reads the log of `C:\dev\Rubiknetic` from WSL (tried, read-only). It would be refused in a Windows worktree, because git in WSL cannot read one; the launcher stops there too. It would also be refused if the row is corrected after the start, even for a typing error.

**3. The agreed sentence is the same everywhere:** scorer, page, `G4_DECISIONS_AFTER_PR3.md` annex 5, and `G4_AFTER_THE_ANSWERS.md` row 8 (`3cc0f415`). **The prepared row, filled in, is accepted** (tested with the row letter for letter). Question 4 itself says the same in shorter words; that is fine, because the scorer reads only the row.
When copying row 8, leave out the "> " at the start of the line: with it the scorer does not find the row and refuses.

**Tests:** new cases 7 passed; with all D45 tests together **245 passed, 2 skipped, 0 failed**. One process at a time, `nice -n 15`, at least 10,738 MB available.

**Not checked:** the launcher and the simulation side, real D45 folders (none exist), the other rows of the two pages on `g7-stranger-test`.
