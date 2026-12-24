# Review of `CORE_ROTATION_RISK_2026-12-24.md` (D61, `7af21f45`) and of the page that rests on it

2026-12-24. DEVELOPMENT; UNSCORED. Independent reader; nothing decided, no answer of the user recorded, nothing of the authors changed. No simulation, no MuJoCo, records read only.
Own script: `docs/review_scripts/core_rotation_check.py` (shares no code with the study). Page reviewed for fairness: `docs/G4_DECISIONS_AFTER_PR3.md`, `g7-stranger-test`, `34c31015` ("the page").
Labels: `FACT` (read or recomputed), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## Verdict

**The study's arithmetic is right and its main message holds: the risk is real and cannot be pinned down. USABLE WITH CORRECTIONS.** Four things that the page builds on it are not right: the repair "two quarter turns", the meaning of the 43 %,
the words "what is new", and the seed evidence.

**The number I would tell the user: "about one in two; anything from about 15 to 80 % fits the data."** Not "38 to 58 %", which looks like a range of uncertainty and is only the distance between two curves.

## Findings, by severity

| | Severity | Finding | Where |
|---|---|---|---|
| F1 | **HIGH** | "Two quarter turns" lowers 38 to 3 % and 58 to 6 % **only because each half is measured alone**. By the study's own tilt rule the twist over both halves is as large as today or larger, never smaller | study section 5, row 3; page annex 1.1, column Q, and "Q first" |
| F2 | **HIGH** | The risk is **not new**. The user was told on 2026-12-20, before he approved round 3, that the scored run passes 30 of 30 with a chance of about 0.33 to 0.35 after a PR3 pass. Core rotation alone was on file at P(30 of 30) = 0.43 | page, "What is new" |
| F3 | **MEDIUM** | "The crooked grip explains 43 %" is wrong. 43 % belongs to three things together: crooked cube, tilt of B's axis, constant offset. **The crooked cube alone explains 24 %** on PR3 | page, "Way II can fail too" and annex 2 (3) |
| F4 | **MEDIUM** | The second seed comparison uses a turn **with an injected fault** (28133, TF4 on that very turn: 0.35) and one after a fault and its retry (28130: 0.61). It does not say so. A third such turn (28132, TF3: 0.90) is left out without a word. No undisturbed repeat remains | study section 4 |
| F5 | **MEDIUM** | "Honest range 1 to 78 %" mixes sources: its lower end is the normal shape, its upper end Weibull. The table itself goes from 0 (Pareto) to 93 % (gamma) and 96 % (exponential) | study "In short"; page |
| F6 | **MEDIUM** | "1.06 to 1.55 degrees left after pressing" comes from **five turns picked because they were large**, four of them two-layer. For one-layer turns PR3 shows something else: the largest rest, 1.57, is on side +x, where D57 expected 0.30 to 0.57 | page annex 1.1, column P |
| F7 | **MEDIUM** | A prepared test of 27 to 40 minutes (C5; its longer brother X4, 1.8 to 2.7 h) asks exactly the open question: does a straight cube turn less? P-208 (1) approved the repeats and names X4 and C5b; **C5 itself is prepared but not named in the log**. The page mentions the repeats in annex 5 as "no gate depends on them" | page annex 5, B2 |
| F8 | LOW | "6 % by luck" (no turn above 1.5 in 72) takes 4 of 105 as exact. With its uncertainty: 9 % on average, 0.1 to 47 % | page 1.3 |

## 1. The number

`FACT`, recomputed: 140 turns, 105 one-layer turns in 18 tours (37 half, 68 quarter); 23 above 1.0, 4 above 1.5, none above 2.0; largest 1.817. Stored values equal my own angles to 2e-13. The 20 clean first draws hold 32 half and 88 quarter turns.
The sides (7 on -y) were taken over from the study.

| Shape | AIC | Risk, 20 clean tours | Left-out tours, log score (higher is better) |
|---|---|---|---|
| Rayleigh, half and quarter apart | **87.7** | **38 %** (mine: 12 to 64) | **-43.6** |
| Weibull, one shape, two sizes (not in the study) | 88.4 | 51 % | - |
| Weibull, apart | 90.0 | **58 %** (28 to 77) | -44.8 |
| gamma, one shape, two sizes / apart | 93.4 / 95.0 | 79 / 81 % | - / -47.0 |
| Weibull, together | 95.7 | 49 % (12 to 81) | -47.2 |
| Rayleigh, together | 97.8 | 20 % (5 to 48) | -49.1 |

- **20 and 49, or 38 and 58?** Both pairs are computed correctly. **Apart is right.** `FACT`: the likelihood ratio favours it (Rayleigh p = 0.0005, Weibull p = 0.007), and so do left-out tours. `INFERENCE`: it is not a hidden degree of freedom, because the reason came before these
  data (G3's rule: factor 1.41 against 2; D51 named the half turn as a cause on 2026-12-20). The mean sizes are 0.83 and 0.60. The 20 % should be dropped: that curve fits worst. For Weibull the choice hardly matters (49, 51, 58).
- **Is AIC sound here?** Only partly. It shows that lognormal and the pooled Rayleigh do not fit. It cannot choose between 87.7, 88.4 and 90.0. And it judges the whole curve, mostly values below 1.2, while the question is about a place where no value exists. That is an
  assumption, whatever the AIC.
- **One figure:** averaged by AIC weights 47 %, by BIC weights 41 %. Choosing the best curve again in every bootstrap draw: middle 47 %, **16 to 75 %**. With vague priors: Rayleigh 42 % (12 to 81), Weibull 61 % (19 to 96). So: about one in two, 15 to 80 %.
- `FACT`, a mild check: both curves expect 4.0 and 4.7 turns above 1.5 (seen 4), and none above 2.0 in these 105 turns with a chance of 58 and 37 %. No tour is worse than another (p = 0.94), so counting turns one by one is acceptable.
- Ten tours: 21 to 35 % is right; with the averaged figure about 27 %.

## 2. Is the crooked cube the cause?

`FACT`:
- The correlation is real: 0.35 for one-layer turns; 0.28 (p = 0.003) with half turn, turn number, carry and handoff held fixed. Of 20 turns with less than 0.4 degrees crookedness none was above 1.0; of 29 with more than 1.0 degree 11 were.
- The line through the data still gives 0.38 degrees for a perfectly straight cube, and the spread falls only from 0.41 to 0.39.
- **43 % on PR3:** reproduced (0.43; 0.31 to 0.58 when tours are drawn again). One-layer turns only: 0.45. For the size alone, which is what the limit judges, it is 27 %.

| Rule, found on D10 + PR2 | Tours left out inside D10 + PR2 | PR3 | PR3, one-layer rules only |
|---|---|---|---|
| crooked cube alone | 0.37 | **0.24** | 0.26 |
| tilt alone | 0.45 | 0.22 | 0.23 |
| both | 0.52 | 0.29 | 0.29 |
| both and a constant | **0.55** | **0.43** | 0.45 |

- **Were the test data used to choose?** The numbers in the rule were not. Which of the rules is quoted was not fixed beforehand, and the text does not say so. `INFERENCE`: little harm, because the same rule also wins inside D10 + PR2 (0.55). With one-layer turns only, "both" would have won there (0.44 against 0.41), and then
  PR3 gives 29 %. Fair wording: "29 to 45 %, all causes together".
- **A trap the study does not name** (`FACT`): the crookedness before the turn is one end of the measured rotation. If every turn put the cube into a new random position, the rotation would look "explained" by the old one. That is nearly what happens: the position after the turn hardly depends on the one before (r = 0.18 and 0.30), and the mean
  crookedness is the same (0.77 before, 0.78 after). Turns do not straighten the cube.

`INFERENCE`: crookedness contributes, but it is neither shown to be the main cause nor excluded. Records cannot settle it; C5 and X4 can (section 4).

## 3. "It belongs to the plan, not to the seed"

- `FACT`: the first comparison is right: 0.08 between seeds, 0.28 between turns. But it is **one** plan of six quarter turns with three seeds and values up to 0.86. The first turn of a second plan, six seeds: 0.13 to 0.29.
- The second comparison must be removed or marked (F4).
- `INFERENCE`: plausible for small quarter turns; for half turns and for values above 0.9 nothing is known. If the spread grows with the value (16 % here), a turn of 1.8 could give 1.5 to 2.1 with another seed, so the seed decides exactly where it matters.
- **What "chance" means.** The simulator is deterministic, and draws and seeds are registered. The result of the scored run is therefore already fixed; nobody knows it. The percentage describes our ignorance, not dice. It stays valid as a forecast, as long as nobody looks.
- **Repeating a tour:** the same seed gives the same value to the last bit and proves nothing. The same plan with a new seed is at best a weak new sample. A failed scored tour would therefore probably fail again with its own plan. For the 72 development turns of way II only **different plans** count, with the scored
  share of half turns (about 19 of 72).

## 4. The repairs

**Two quarter turns (F1).** `FACT` (small-angle geometry, the study's rule): let the grip give way by a share k. One half turn twists the cube by 2k per degree of tilt. Two quarter turns give 1.41k and a smaller second part, in directions 23 to 90 degrees apart (k from 0.3 to 1), so they add up:

| k | half turn | first quarter | second quarter | **both together** | against the half turn |
|---|---|---|---|---|---|
| 0.30 | 0.60 | 0.42 | 0.32 | **0.73** | 1.22 times |
| 0.50 | 1.00 | 0.71 | 0.50 | **1.12** | 1.12 times |
| 0.67 (G3) | 1.34 | 0.95 | 0.71 | **1.41** | 1.05 times |
| 1.00 | 2.00 | 1.41 | 1.41 | **2.00** | 1.00 times |

- 3 and 6 % are recomputed and right **for halves judged one by one** (0.031 and 0.056).
- Over both halves: mean 0.87 if the measured quarter turns are joined at random, against 0.83 for today's half turns. For the 32 half turns this gives 39 % for a sum above 2.0; by the tilt rule 37 to 85 %, depending on k. Today: 37 and 57 %. `INFERENCE`: **no improvement is to be expected; it hides the twist.** The tilt explains only part of
  the twist, so this is an expectation, not a proof.
- The page names this danger and wants the sum judged as well. That is right. But then its own check (no half turn above 1.5 over both parts) would probably fail: 9 to 20 % of half turns would be above it, and there are about 19. "Q first" would then use up one of the two attempts. Its gain for the wrist joint is a separate reason and stays.

**Pressing the cube straight.** `INFERENCE`, three rough readings of the one-layer records: leaving out the part of each turn towards "straight" gives 1 % (Rayleigh) and 9 % (Weibull); leaving out the crookedness term of the rule 10 and 9 %; taking the position after the turn as drawn mostly anew 8 and 21 %. **On paper this is the only listed repair of the crookedness that
lowers the real twist.** All this assumes a perfectly straight cube, no harm by the pressing itself, and that crookedness is a cause. Against it: the part not towards "straight" was 1.57 (PR3 s28169 t18), 1.35 and 1.31 degrees in single half turns; the first two on sides +x and -y.

**What D51 and D57 say.** D57's 1.06 to 1.55 are the parts across for its five ±y half turns among eleven turns chosen for being above 1.5 (F6). D51 had already demoted the crooked cube to a partial cause for half turns and wrote the test: **C5**, one-layer half turn PR2 s28154 t4 (1.48 degrees from only 0.48 degrees of
crookedness), cube set straight before the turn; 1.0 or more means the half turn itself is the cause, 0.5 or less the crookedness. It is a diagnostic state edit, never for a scored path. `FACT`: no result file of X4 or C5 is on any pushed branch.
`PROPOSAL`: run C5 (needs a yes, it is not in P-208 (1) by name) and X4 before deciding which repair to build. If C5 gives 1.0 or more, pressing will not save way II.

## 5. Both risks together, 52 to 68 %

- `FACT`: low release loads do go with crookedness after a carry (Spearman -0.41, p = 0.0003, 75 releases). But the size of a turn does not go with the load of the next release after a carry (-0.09, p = 0.6, 40 pairs), nor a tour's largest turn with its lowest load (0.10, p = 0.7, 18 tours). s28170, the second tour with a noticeable
  chance of a false stop, has one of the straightest cubes and the smallest mean turn.
- `INFERENCE`: independence is acceptable. The two extremes bound it: 38 to 58 % if the risks always strike together, 61 to 81 % if never. The error from independence is small beside the uncertainty of the 38, the 58 and the 23 (0 to 53) themselves.

## 6. Are ways I and II described fairly?

**Mostly yes:** both have a strong objection, the page admits that its figure is young, that the round proves little, and that it is a fourth round after "no fourth round". Not fair or not complete:

1. **"What is new" (F2).** `G4_ROUND3_CONFIRMATION_SHEET.md` line 293: "given a PR3 pass, P(scored 30/30) is about 0.33-0.35"; `G4_SCOPE_DECISION_BRIEF_FILLED.md` line 247: core rotation alone 0.43 for 30 tours. The page's 32 to 48 % is the odds the user accepted when he approved round 3. **What changed is the name of the risk, not its size.**
   This weakens the reason given for switching from way I to way II.
2. Way I gets a number, way II "not known". One can be given: if the repair does nothing, way II passes the round's rotation check in 65 to 79 % of cases and then faces the same scored risk as way I. Weeks later, with a new round on record.
3. Q is offered as the first repair with "38 % would become 3 %" (F1). A reader takes this for the strongest argument for way II. It should go.
4. The order of work: C5 and X4 together cost about 2.3 to 3.4 machine-hours by D51's estimate and need no change of the robot program. Neither way's text offers "first ask, then choose".

**Facts that would change my reading** (no decision): towards way II: C5 at 0.5 or less, or a development run with pressing in which the half turns shrink clearly. Towards way I: C5 at 1.0 or more, because then no listed repair touches the cause without changing the claim.

## 7. Not checked

The sides of the scored turns (planner) and the study's normal and Pareto rows; the course of the twist inside a turn (not recorded); whether two quarter turns re-seat the cube when B opens in between; machine times and calendar of way II; whether X4 and C5 still run on the present code; two-layer turns beyond the rule table. The authors' tests were read, not run.
