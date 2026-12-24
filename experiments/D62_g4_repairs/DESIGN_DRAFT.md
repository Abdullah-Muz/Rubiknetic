# Way II: pressing the cube straight, first on the present robot

**Replaced for the first step by `DESIGN_V3.md` (2026-12-24, after P-233 and P-234).** Withdrawn there: "the whole gain for half turns comes from side -y" (3.1, 9), the use of D57's changed `seq_tour.py` (it is on the frozen list), and the hours of section 6. The text below is unchanged.

**SECOND DRAFT on paper, 2026-12-24. UNSCORED. Nothing is decided, built or run; no answer of the user exists.** Everything is a `PROPOSAL` unless marked; *guess* marks guesses. Whether this page is used at all is the user's choice after the straight-cube test.

The first draft (`dfad6d51`) was reviewed as "a good base, NOT READY" (`docs/REVIEW_REPAIR_DESIGN_2026-12-24.md`, `b207994f`). Its order and its go-on numbers no longer hold; section 9 lists every change. Lines: `main` at `49cac47f`; D57 = branch `g4-optionA-dev`, never run. Numbers: `p_first_numbers.py`, `results/p_first_numbers_2026-12-24.json`;
the older ones in `repair_numbers.py`. A limit above 2.0 degrees is not considered. All chances below concern **only the twist of the cube in arm A's grip** in the 20 clean scored tours, as "Rayleigh / Weibull". They rest on 105 turns: good for comparing, not for the second digit.

## 1. In short

1. **Order:** first the straight-cube test, then pressing (P) alone **on the present robot**, then the approved joint ranges (J) and joint speed (S), then one new practice round. If P fails, the present robot was never changed and round 3 stays valid.
2. **What P can reach:** arm B can straighten the cube about two of three axes. That is about **0.7 of what a perfectly straight cube would give**. Risk by the fitted rule: 38 % today, about 17 % with P, about 11 % with a perfectly straight cube (Rayleigh).
3. **Go on or give up:** the same tours, the same turns, with and without P. The runs without P exist already: round 3.
4. **Nothing is replaced silently.** G4 gets a turn function of its own with its own name, and G4's text says that its turn is no longer the one G2 tested.
5. **Left out:** a half turn as two quarter turns (it splits the twist, it does not lower it) and another drop rule (only calculated beside the old one).

## 2. What the straight-cube test means for this plan

The test (`C5_X4_READINGS_BEFORE_RUN.md`) measures what a cube that is straight about **all** axes would take away. P reaches about 0.7 of it. "At best" = P presses perfectly within its reach and does no harm.

| Result | Share measured | Risk left with P, at best | Meaning for this plan |
|---|---|---|---|
| **B** | whole range at 0.10 or below | 30 / 50 % or more (today 38 / 58) | **This plan has no reason.** Sections 3 to 6 are dropped. J and S would remain approved but not carried out; that is another question |
| **A, small** | estimate 0.15 to 0.35 | 26 / 46 to 13 / 29 % | P has a reason to be tried, but hardly halves the risk. Section 5 would most likely end "not decided". Worth the time only if a small gain is enough for the user (question 1) |
| **A, clear** | estimate 0.35 or more | 13 / 29 % or less; at 0.5: 6 / 18 % | P could at least halve the risk. The plan as written |
| **C, open** | range too wide or between the borders | the values at **both** ends of the range | The test did not decide. The plan can neither be supported nor dropped by it. What the test says about single turns can still be used for choosing P's settings |
| **C, "disagree"**, share small, but the straight cubes twist less | - | not known | Straightness may still help, by its size and not its direction. P would be a fair try, with no number to expect |
| **C, "disagree"**, share large, but the straight cubes twist as much | - | about today's | Something else twists the cube. P has no good reason |
| none (too few turns count, program error) | - | - | as if the test had not been run |

- **No result says that P works.** The test sets the cube straight by hand; P has to do it with the gripper.
- Way I does not change with any result: 62 / 42 % that the scored run stays under 2.0.
- Way II has one place more to fail: the new round. By the review's estimate it is worse than way I for a share below about 0.10 and about equal up to 0.20.

## 3. Repair P

| | |
|---|---|
| What exists | D57's `opta_hooks.py`, `pre_turn` (phases SQ1 to SQ6); 9 guarded places in `seq_tour.py` (20 lines); 146 tests with stand-ins |
| What it does | before a turn B grips loosely at **two-layer depth** across A's pads, A loosens to a holding force, B pushes 0.5 to 1.0 mm beyond contact and back, A closes again, B leaves. The turn follows unchanged. No cube position is read |
| Scope | all turns (`all`) |
| Off | `OPTA = None`; the program is then the present one, byte for byte |

### 3.1 The two axes it reaches

B always comes from +x and pushes along its own pads' direction. About that direction it cannot turn the cube. `FACT` (geometry, tested):

| Side of the turn | Straightened | **Not** straightened | Half turns: mean square today / with P / all axes |
|---|---|---|---|
| +x | A's pad normal, A's approach axis | **the axis across A's pads** | 0.75 / **0.81** / 0.63 (14 turns) |
| +y | A's pad normal, the axis across | A's approach axis (hardly matters for the tilt) | 0.61 / 0.76 / 0.76 (15) |
| -y | the same | the same | **1.91 / 0.76** / 0.76 (8) |
| **all** | | | **0.94 / 0.78 / 0.71** (37); quarter turns 0.47 / 0.34 / 0.30 (68) |

- `INFERENCE` from the fitted rule: **the whole gain for half turns comes from side -y, that is from 8 turns.** On +x and +y the rule expects none, or a little harm. The review's own fit gives 0.73 and 0.66; the part that P reaches is nearly the same (0.7 and three quarters).
- The largest turn of round 3 (R2, side +x, 1.75 degrees) twisted mostly about the axis that P does not reach.
- The rule explains less than half of the twist and was fitted and applied to the same turns.
- **D57's check A4-1 must change:** it asks for at most 0.5 degrees about pad normal **and** approach axis on every turn. For ±y it must ask for pad normal and the axis across; otherwise P fails, or a setting is chosen, for a reason that does not matter.

### 3.2 The shift of the cube

- The push leaves the cube about 0.5 to 1 mm further along B's direction in A's grip, before **every** turn. The controller's estimate of where the cube sits is not updated (D57 review, m6; D57 only records it).
- **Limit:** each pressing may move the cube by at most **1.0 mm** in A's grip, the value the handoffs already use. Above it the tour fails in development.
- **Reported:** the sum of the shifts between two handoffs, and the result of the next handoff.
- **Open:** correct the estimate by the commanded push? That needs no cube position, but it changes `seq_tour.py` beyond D57's 20 lines. Without it the next handoff starts with a known error. To be settled in the design page, before any run.

### 3.3 How the pressing is judged

`FACT`: the scorer already judges every phase, also new ones, for support, forbidden contacts and depth between the cube's pieces. Really new:
1. the twist of the pressing itself: at most 2.0 degrees. Without this rule P could move twist out of sight, because a turn's value begins after the pressing;
2. the shift (3.2);
3. reported: the sum of twist from before the pressing to after the turn, the largest depth of both arms' pads, the smallest holding force.

### 3.4 Weak points

- A holds with little force for about 2 s: a drop is possible.
- **B's room is unknown on the sides ±y:** 57 of 105 turns. The compiler never checked this grip there. This check comes first; it needs no tour.
- Five values have to be chosen: holding force, push, opening, assumed mass, safety factor (D57 requires all five).
- **The claim:** G4 covers one-layer receives (P-211). The pressing is no receive, so the claim stays true, but P-211 (a) also says that the controller code is unchanged. A new row must name P-211 and add "with a two-layer pressing grip before each turn" to the scope phrase.
- P-168 D-8 allowed an alignment step only if the pilot shows more than about 1 degree. That is met and must be named in the row.

## 4. Joint ranges (J) and speed of the way back (S): only after P

Both were approved and never carried out. They hardly touch P: J changes the arms' postures, S only the way back.

**J.** As in the first draft: `build_model.py --revision 1305+ --clip-1305-spec-limits` writes a model under a new name; a small new G4 file names model and calibration; all plans are made anew. One correction: `seq_tour_dev.py` reads the calibration before `seq_tour.run` begins, so the choice of model must come before that.

**S.** B's way back lasts 1.0 s whatever the angle (`two_arm.py` 813-821, G2-frozen). **No replacement of this function at run time.** Instead G4 gets **its own, openly named function** in a new file, and `seq_tour.tt_move` (866-874), the only place that calls it for a turn, calls that one. Only the time of the way back differs. With a margin of 8 % on 3.14 rad/s: 1.70 / 2.55 / 3.40 s for
180 / 270 / 360 degrees; the first draft's 1.57 s had no margin.

**The trap with fault TF4.** `FACT`: `tt_move` starts this fault by setting `TA.OPEN_MIDTURN` in `two_arm.py` (869, 874), and `move` reads it from its own file (785). A copy in a new file would read **its own** switch: the fault would no longer happen, the tour would pass, and a comparison of the two texts would not notice. So:
1. the new function reads all its switches from `two_arm`;
2. a test with a stand-in shows that the switch set by `tt_move` arrives;
3. the TF4 smoke tour runs on the new version **before** any long run, and the hand must be seen to open in mid-turn.

**What G4 has to say about G2.** G2's files, records and sign-off stay untouched. But G4's text calls its turn "G2's move". With S it is another function, with J another model, and with P the turn starts from a pressed cube. Then:
- G4's text says in its first section: "The turn differs from the one tested in G2: ..." and names the differences. G2 supports G4 only by similarity;
- every record names the version of turn function and model that really ran;
- the new files stand in G4's list of frozen files and in its controller list;
- *for the user or the reviewer:* run G2's turn trials again on the new version (3.2 h)? Not needed for G4's own claim, but it would close the gap.

## 5. Go on or give up: the same turns with and without P

**Without P the runs exist:** round 3 has 10 one-layer tours (20 half turns), PR2 has 5 (9 half turns), with plans, seeds and records. They are taken whole, not picked by their values. `seq_tour.py`'s list of allowed seeds contains them; D57's own list does not and needs a line and a sentence in the decision row. Their seeds become development seeds. Round 3's result as a record does not change.

First condition: with P switched off, the program must repeat one tour of each round bit for bit. If PR2's does not, only round 3 is used.

**Number:** G = the part of the mean square of the half turns' twist that goes away with P, over the same turns, with a 95 % range from drawing whole tours. Quarter turns are reported in the same way beside it.

| | Rule |
|---|---|
| **Stop at once** | a turn above 2.0 with P, a drop, a contact or safe stop that the same tour did not have without P, a pressing above 2.0 degrees or 1.0 mm |
| **Go on** | G at least **g**, and the whole range above 0 |
| **Give up** | the whole range below **g**, or G at or below 0 |
| **Not decided** | anything else. After round 3's ten tours: add PR2's five. After fifteen: back to the user with the range, no further tours |

**g is a question of value, not of statistics** (question 1). Proposed for discussion: g = 0.25, "the risk is at least halved": 38 to 12 %, 58 to 28 %.

**What this rule would do** (`p_first_numbers.py`; 2,000 made-up developments per case, g = 0.25; range of three assumptions about how much of its own twist a turn keeps when P is added):

| P really removes | 10 tours: go on | 10 tours: give up or stop | 15 tours: go on | 15 tours: give up or stop | First draft's rule, 15 tours |
|---|---|---|---|---|---|
| 0 | 4 to 5 % | 51 to 57 % | 3 to 4 % | 49 to 62 % | 2 % |
| 0.2 | 15 to 24 % | 18 to 24 % | 18 to 28 % | 15 to 19 % | 10 to 11 % |
| 0.3 | 25 to 45 % | 6 to 12 % | 33 to 59 % | 3 to 8 % | 25 to 33 % |
| 0.5 | 59 to 89 % | 0 to 2 % | 74 to 96 % | 0 to 1 % | 87 to 91 % |

- **Better than before:** a repair that removes 0.3 is thrown away in 3 to 8 % of cases. The first draft's rule refused it in 67 to 75 %.
- **The price:** "not decided" is frequent, 37 to 63 % between 0.2 and 0.3. Fifteen tours cannot do more. The review's rough estimate was more hopeful (0.3 seen in 64 %, 0.5 in 93 % of cases with twelve pairs); it asked only for "more than nothing", not for g.
- By section 3.1 the fitted rule expects about 0.18 for half turns. **If that is right, "go on" comes out in about one case in five.** Only a clear result of the straight-cube test would raise this expectation.
- "No turn above 1.5" is now only reported.
- **Even a full success proves little.** It shows that the whole distribution moved, not that the tail is gone.

## 6. Steps and hours

*Guesses* on measured bases: 2.34 h per tour, about 0.3 h more with P.

| Step | Hours | Ends if |
|---|---|---|
| 0. straight-cube test, after the user's yes | 3.3 to 5.8 | see section 2 |
| 1. design page finished and reviewed; B's room at ±y calculated; D57's checks changed; tests | no tours | B has no room at ±y: P would work on 48 of 105 turns only, those with no expected gain. Then stop |
| 2. identity, P switched off: one tour of each round | about 5 | not identical |
| 3. TF4 smoke tour with P's program | about 2 | the hand does not open |
| 4. settings: six cells on the seeds 29881-29886 | 18 to 28 | no cell passes |
| 5. P on round 3's ten tours | about 26 | section 5 |
| 6. only if not decided: PR2's five | about 13 | section 5 |
| **Until P is answered** | **about 51 to 74** plus step 0 | |
| 7. J and S on top: plans, identity, TF4 again, a few tours | 20 to 30 | |
| **Together** | **about 71 to 104** | of the page's 120, not counting step 0 |
| 8. one new round, ten tours; needs new rows | 24 to 28 | |

A second attempt with P would not fit into 120 hours.

## 7. Before the first run

1. The straight-cube test's result, read by its fixed rule.
2. This page as a finished design, reviewed by somebody who did not write it.
3. A decision row with the user's own dated words: P with its scope, the grid of settings and the rule for choosing one (without the old A4-1); the addition to P-211's scope phrase; P-168 D-8; use of round 3's and PR2's seeds for development; the rules and g of section 5; the shift limit; hours and what happens then.
4. For J, S and the new round **a second row, only after P has succeeded**: it would amend P-209 and P-210 (2), name J (P-17, P-96, R2-15) and S (R2-17), the statement about G2, and that round 3 is no longer the base.

**What replaces the bit-for-bit comparison**

| Stage | Comparison |
|---|---|
| all switches off | bit for bit with the stored record |
| P on | everything before the first pressing bit for bit; after that the same turns side by side |
| S on | bit for bit up to the first way back that takes longer; then the same phases in the same order |
| J on | same steps and grasps for the same draw, hand poses within 0.02 mm, all joints inside. Limits for comparing distributions: *open* |

**Drop check:** the present rule keeps deciding. "One more window before a stop" is calculated silently in all these runs, in D45 as well. It is the only form without a new number; the idea came after round 3, and that must be said if it is ever used.

## 8. Questions for the user (only if the test's result gives this plan a reason)

1. **How much help is enough to go on?** For example "the risk is at least halved" (g = 0.25), or any clear improvement.
2. **P first on the present robot, or first the full new base (J and S)?** P first is cheaper if P fails, about 50 to 75 hours and nothing changed. The full base first is cheaper if P works.
3. May P grip the cube two layers deep, with the added words in G4's claim?
4. If P fails: back to way I with the risk written down, or end G4 here for now?
5. Drop check: keep the present rule until P has been seen, or name the other form now?

## 9. What changed against the first draft

| Review | Change |
|---|---|
| R1 the go-on rule rejects a working repair | Agreed. Paired comparison instead of fixed limits. **One difference:** I ask for g, not only for "more than nothing". Case: a repair that removes 0.10 leaves 26 / 46 %; seen clearly, it would still cost weeks and a round for little |
| R2 P reaches two axes | Agreed, section 3.1. My fit gives 17 / 11 % where the review has 12 % for P. New: nearly all the expected gain is on side -y. "38 becomes 11 %, at best 2 %" of the first draft assumed a perfectly straight cube |
| R3 P first | Agreed |
| R4 TF4 | Agreed, section 4 |
| R5 shift | Agreed, section 3.2 |
| R6 G2 | Agreed, section 4 |
| R7 no margin | Agreed: 1.70 s |
| R8 small errors | Agreed: five values, not four. "1.06 to 1.55 degrees remain" is withdrawn (D61 note, section 9). Three rules called new were not new |
| Silent replacement of `TwoArm.move` | Withdrawn; a named G4 function instead |

**Repair Q** (a half turn as two quarter turns) stays out: the mean square is 0.943 for a half turn and 2 x 0.471 for two quarter turns, so the chance over both parts stays at 38 %.

## 10. Not checked

Nothing here was built or run. B's room at ±y; the real size of the shift; whether P does harm on +x and +y, as the fitted rule hints; the time of a pressing; whether PR2's records can be repeated by the present program; whether the choice of model reaches the compiler's child processes; J together with P. The made-up developments draw from the same 29 half turns that the plan would use.
