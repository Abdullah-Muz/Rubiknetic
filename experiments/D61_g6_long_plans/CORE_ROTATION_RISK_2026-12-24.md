# Core rotation: could one turn above 2 degrees fail G4's scored run?

2026-12-24. DEVELOPMENT; UNSCORED; no recommendation. No simulation, no MuJoCo; all records read only. Script `core_rotation_study.py`, tests `test_d61_core_rotation.py`, numbers `results/core_rotation_study_2026-12-24.json`. Lines and rows: `main` at
`49cac47f`. PR3 ended with a mechanical PASS under exception V8, not accepted by the user yet.

> **Corrected on 2026-12-24, see sections 8 and 9.** Headline now: about one in two; about 15 to 80 % fits the data.

**In short.** Before most turns arm A holds the cube slightly crooked, so arm B turns the layer about an axis that is not quite the cube's own. That forces the held cube to give way in arm A's grip, most in half turns. For the 20 clean scored tours the chance of at least one value above 2.0 degrees is
**about 40 to 60 % with the shapes that fit best, with an honest range from about 1 to 78 %. The data cannot decide it.** For one solve of 20 turns: about 12 to 21 %.

## 1. What is measured, and why 2.0?

- `FACT`: the orientation of the cube's **core in arm A's gripper frame**, once before arm B settles and closes, once after B has opened and turned back; the value is the angle between the two (`two_arm.py`, lines 754 and 844 to 849). It contains every turning of the whole cube in A's grip. All 140 values were
  computed again from the stored poses, with no difference.
- `FACT`, origin: review 1 of G2 (item 10) asked for a limit, because "the whole cube could turn 5° in arm A's grip during a turn and still pass every judged check". P-123 (line 202) set 2 degrees. G2's plan, section 8: "The limits are set from what the task needs, not tightened to the pilot", "2° core rotation: about 1 mm at the
  cube's corner radius"; section 0.4: "2° is beyond the observed tail" (0.32 on average, largest 1.21).
- So it was meant as a **task tolerance**, chosen with G2's margin in view, not as a physical limit: nothing is lost or blocked at 2 degrees (`INFERENCE`; after PR2's three turns above it the observed cube state was right).
- `FACT`: G4 took it over unchanged (P-183 D1, line 262), for turns **after handoffs**, which G2 did not have. It is also judged for the turns before the fault in the ten fault tours (`criteria.py`, lines 1505 to 1517).

## 2. The mechanism

**The rule from G3** (`rca_core_physics`): if the axis of the turned layer is tilted against arm B's roll axis, a turn by the angle a forces the held cube to turn by 2 sin(a/2) times the tilt: 1.41 times for a quarter turn, twice for a half turn. In G3 this gave r = 0.97, with a factor of 0.67, because the grip gives way only partly.

**In G4's records** (`FACT`; rules found on D10 and PR2, 80 turns, tested on PR3, 60 turns; "explained" = share of the summed squares of the rotation across A's approach axis):

| Rule | Found on D10 + PR2 | **Tested on PR3** | the other way round |
|---|---|---|---|
| tilt between B's axis and the face axis | 0.46 | **0.22** | 0.41 |
| how crooked the cube lies in A's grip | 0.39 | **0.24** | 0.34 |
| both | 0.54 | **0.29** | 0.48 |
| both and a constant offset | 0.60 | **0.43** | 0.55 |

- **The direction is confirmed on unseen data, but more than half (57 %) stays unexplained** (45 % the other way round). The size alone is predicted worse: correlation 0.52. Large values with hardly any tilt exist (PR2 s28160 t8: 1.56 at 0.09 degrees).
- 94 % of the squares lie across the approach axis, 62 % about the normal of A's pads: two flat pads hold least against that.

**Single causes**, correlation with the size (D10 + PR2 / PR3):

| | | | |
|---|---|---|---|
| cube crooked in A's grip | 0.37 / **0.42** | handoffs before | 0.22 / 0.22 |
| tilt x 2 sin(a/2) | 0.43 / 0.29 | time since A's grip | 0.18 / 0.22 |
| half instead of quarter turn | 0.38 / 0.26 | directly after a carry | 0.25 / 0.06 |
| turning torque | -0.09 / 0.11 | B off its target | -0.29 / -0.13 |
| pads pressed in | -0.17 / -0.06 | torque of B's way back | 0.26 / 0.05 |

- Half turns: 0.83 on average against 0.60 (c1); on side -y 1.32 (8 turns), the highest group. **B's fast way back is not a cause:** the cube turns by at most 0.06 degrees in that time. The grip force was the same in all tours, so its effect cannot be seen.
- **Why G4 is larger than G2** (`FACT`, c1): before the first handoff 0.26 degrees (5 turns; G2: 0.33). After one to four handoffs 0.72, and it stays there (0.69 and 0.72 later). The cube lies more and more crooked (0.29, 0.66, 0.75, 0.93 degrees), but the rotation does not follow further. Two-layer receives leave it more crooked: 0.99 and 1.17.

## 3. How likely is a value above 2.0?

**Data** (`FACT`): 18 c1 tours, 105 turns: 23 above 1.0, 4 above 1.5, none above 2.0; largest 1.817. The first draws of the 20 clean seeds, all taken as registered, hold 32 half and 88 quarter turns (7 half turns on side -y).

| Shape of the tail (`ASSUMPTION`) | Fit (AIC, smaller is better) | 20 clean tours | One solve of 20 turns |
|---|---|---|---|
| **Rayleigh** (two equal random parts) | **87.7** | **38 %** (12 to 66) | 12 % (3 to 26) |
| **Weibull** | **90.0** | **58 %** (26 to 78) | 21 % (8 to 34) |
| normal, for each side and size | another kind of fit | 38 % (1 to 60) | 14 % (0 to 26) |
| gamma | 95.0 | 81 % (54 to 93) | 34 % (17 to 47) |
| lognormal | 110.9, does not fit | 99 % | 60 % |
| exponential above 1.0 / above 0.8 | tail only | 63 % (14 to 89) / 78 % (34 to 96) | 15 % / 22 % |
| generalised Pareto above 0.8 | tail only | 4 % (0 to 50) | 1 % (0 to 11) |

In brackets: 95 %, whole tours drawn again (1,000 times). With the first turn of the ten fault tours, which is judged as well, each value rises by up to 3 points.

- **Both first estimates come out again: they are two assumptions about the same 23 values, not two findings.** The Pareto fit takes 1.8 for about the end of the scale; the exponential lets the tail run on. The three two-layer values (2.16, 2.19, 2.26) show that 2 is no end of the scale there, but also none far above it.
- **Without any shape** the data allow almost everything: up to 96 % for 20 tours. A uniform prior on the rate per tour gives 51 %.
- **How many more?** Turns without a single value above 2.0 needed to show (95 %) that the chance for 20 tours is below 50 / 20 / 10 / 5 %: **519 / 1,612 / 3,412 / 7,009**, or 87 to 1,170 tours. Ten more tours decide nothing.
- **Check on the past:** the same shapes, found on D10 and PR2 alone, gave PR3 a chance of 49 % (Rayleigh) to 86 % (gamma) for a value above 2.0. There was none. That speaks mildly against the heavy tails, no more.
- **G6** (`ASSUMPTION`: turns 7 to 20 behave like the later ones here, and G6 uses the same limit): no growth was seen after the first handoffs. Nothing was ever measured beyond six turns in one tour.

## 4. Noise or plan?

`FACT`:
- The same seed again gives the same value to the last digit (tour 28129, three runs).
- **The same sequence with another seed gives nearly the same value.** Fixed tour of six quarter turns, c1, three seeds: turn D 0.146, 0.146, 0.139; L 0.80, 0.63, 0.56; R 0.86, 0.77, 0.68. Spread between seeds 0.08, between turns 0.28. With two-layer receives the seed counts as much as the turn (0.18 and 0.17).
- A second sequence, turn 2 (D), three seeds: 0.29, 0.61, 0.35: more spread.

`INFERENCE`: with c1 most of the value belongs to the plan, not to chance. A scored plan with a high value would probably keep it with another seed. **No half turn and no value above 1.4 was ever repeated with another seed**; there the spread is unknown.

## 5. Possible repairs, only listed

| Repair | Controller path? | PR3 under P-210 (2) | Testable offline? |
|---|---|---|---|
| state the risk in the plan and leave everything | no | stays | - |
| another limit, or measuring the held layers instead of the core (options D and E) | no, `criteria.py` | stays ("only scoring ..."), but made after seeing the values; P-208 (4), line 287, did not choose them | yes, on the records |
| a half turn as two quarter turns | planner or sequence; the plan asks for half turns too | plans and claim change | only by estimate: 38 % would become 3 % (Rayleigh), 58 % 6 % (Weibull); the exponential shape does not see the difference |
| pressing the cube straight before a turn or after a handoff (option A, D52) | yes, `seq_tour.py` | **ends its role** | no, needs the simulator |
| turning B's axis by the known error between the arms | yes | **ends its role** | partly: the arms' share of the tilt is 0.47, the cube's 0.64 degrees, so most would remain |
| seeing the tilt with the cameras | yes, and G5 | **ends its role** | no |
| leaving out side -y for half turns | allowed steps, plans | plans change; to be decided | yes for plans, no for the values |

## 6. What this means for way I and way II

`FACT` or arithmetic; no recommendation.
- **Way I:** the controller stays as in PR3, so this risk applies in full to the scored run. It comes on top of the drop check's 23 %: together about 52 to 68 % for at least one of the two (`ASSUMPTION`: independent; 38 and 58 % from above). Neither can be shown to be smaller with the data at hand. The page
  `G4_DECISIONS_AFTER_PR3.md` does not name this risk.
- **Way II:** new joint ranges and plans do not touch the mechanism. Every turn's value would be a new one, because the arms' postures change; whether better or worse is unknown. The new round of ten tours would meet the same risk: about 21 to 35 %. A failure would then come in a pilot, not in the scored run, and a repair in the
  controller could be tested in the same round.
- In both ways a changed limit would be a change after seeing the data.

## 7. Not checked

The course of the rotation inside a turn (only the phase ends are stored); the contact forces of A's pads during turns; other grip forces; half turns with a second seed; tours of more than 32 operations; draws that would replace one that does not compile; the development tours' controller versions (used only in section 4).

## 8. Correction, 2026-12-24 (later the same day)

**The row "a half turn as two quarter turns" in section 5 is misleading.** "38 % would become 3 %" holds only if each quarter turn is judged by itself. `FACT`: by the tilt rule the two parts stand at right angles and add up to the twist of the half turn; in the c1 records the mean square of a half turn is 0.943, that of a quarter turn 0.471, so two of them
give 0.942 (ratio 2.0, 95 % 1.4 to 2.9). Judged over both parts the chance stays at 38 %. **Splitting is no repair;** it splits the number. Source: `D62_g4_repairs/repair_numbers.py`, `DESIGN_DRAFT.md`. The other figures of this page do not change. The ratio of 2.0 also supports the mechanism of section 2.

## 9. Corrections after the review, 2026-12-24

Review: `docs/REVIEW_CORE_ROTATION_RISK_2026-12-24.md` (branch g4-decision-audit, 09e8559f). Where this section differs from the sections above, this section holds.

**The headline now reads: about one in two that at least one of 20 clean tours goes over 2.0 degrees; about 15 to 80 % fits the data.**

| Point | Correction |
|---|---|
| **F1** two quarter turns | Agreed, no repair (section 8). **One difference:** the review finds both parts together 1.05 to 1.22 times the half turn if the grip gives way only partly; I find 1.00 for every share. Case, share 0.5: the review lets the cube give way once per turn (0.71 and 0.50, together 1.12 against 1.00). I let it give way step by step while the layer turns; a half turn is then nothing but its two halves, and the sums are equal by construction. Which picture is right is not measured. Neither makes splitting a gain |
| **F2** not a new risk | Agreed. `G4_ROUND3_CONFIRMATION_SHEET.md`, line 293, already gave P(scored 30 of 30) about 0.33 to 0.35 after a pass of round 3, and `G4_SCOPE_DECISION_BRIEF_FILLED.md`, line 247, 0.43 for the core rotation alone. This page refines an old warning |
| **F3** the crooked cube's share | Agreed. The crooked cube **alone** explains 24 % on PR3. The 43 % belong to crooked cube, tilt between the arms and a constant together: "29 to 45 %, all causes together". The size of the turn alone gives 27 % |
| **F4** other seeds | Agreed. In section 4's second comparison, seed 28133 had an injected fault on that very turn (TF4, 0.35) and 28130 comes after a fault and its retry (0.61). 28132 (TF3, 0.90) was left out without a word, my omission. **That comparison is withdrawn.** Left are three quarter turns of one sequence with three seeds. For half turns and for values above 0.9 nothing is known, so "belongs to the plan, not to chance" holds only for small quarter turns. The simulator is deterministic: the percentages describe what we do not know, not dice |
| **F5** range | Agreed. "1 to 78 %" joined the lower end of one shape to the upper end of another. The review's own weighing gives 47 % (AIC), 41 % (BIC), 16 to 75 % (bootstrap that chooses the shape anew), 51 % (one Weibull shape, two sizes). Not recomputed by me |
| **F6** what pressing leaves | Agreed. "1.06 to 1.55 degrees left" comes from five turns picked for being large, four of them two-layer. It is no estimate for one-layer turns. The largest rest there is 1.57, PR3 s28169 t18, on side +x, where D57 expected 0.30 to 0.57 |
| **F8** "6 % by luck" | Agreed. With the uncertainty of the rate it is 9 % on average, 0.1 to 47 %. The "4 %" and "0.4 %" in `D62_g4_repairs` need the same caution |

**Two more traps.** The crookedness before a turn is one end of the measured rotation, so the two are related by arithmetic as well as by mechanics. And turns do not straighten the cube: 0.77 degrees crooked on average before, 0.78 after.

F7 (test first): `D62_g4_repairs/C5_X4_READINGS_BEFORE_RUN.md`. Nothing has been run.
