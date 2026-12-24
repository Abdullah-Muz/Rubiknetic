# Second opinion on audit findings A1 and A2 (2026-12-24)

Checked from the sources, not from `DECISION_AUDIT_2026-12-24.md` (`cd242e35`). Read-only: no run, no signed-off file changed, no decision made. Labels: `FACT` (read in a file), `INFERENCE`.

| | Result | What to correct in the audit |
|---|---|---|
| **A1** | **Confirmed, with corrections** | "measured in the real cube CAD, M7's corner magnets" is too strong, see 1.1. The user **was** told once, before M7, see 1.2 |
| **A2** | **Confirmed** | nothing; one addition in 2 |

## 1. A1: the wall over the corner magnets

### 1.1 Are 0.175 mm and 0.4 mm comparable?

| | 0.175 mm | 0.4 mm |
|---|---|---|
| Part | a piece of **one** cube mechanism, taken from a CAD model. Not a measured cube; its licence is unconfirmed | the **simulated** piece |
| Magnet | 4 x **3** mm at M5's positions (`side_checks/realfit/positions.json`, `stage4_m5_positions.log`) | 4 x **2** mm, M7's own (`r0_magnet_fit.py`, `r3_static.json`) |
| Where | same place in both: the plastic between the magnet's outer face and the neighbouring piece | the same |
| Edge radius | does not matter; the magnet sits far from the rounded edge | the same for 1.8, 2.5 and 3.6 mm |

- `FACT`: with M7's 4 x 2 mm magnets the measurement was never made. The protocol marks it "TODO" and gives the same wall as `INFERENCE` (table P3).
- `FACT` (code): the magnet's outer face is placed 0.4 mm behind the simulated face, whatever its length (`magnets.py`, `layout`, lines 138 and 145). So the same 0.175 mm follows by simple arithmetic from the committed log. `INFERENCE`: I regard it as safe.
- **Why they differ:** the CAD cube has a wider gap between its pieces (0.25 mm against 0.05 mm), and at the corner this comes out of the wall. The question that the pre-registration calls unresolved (line 97: 0.25 mm or 0.033 to 0.038 mm) concerns the gap between pieces. The wall was measured directly and does not hang on it.
- `FACT`: 0.4 mm is the simulation's own default. No source was found that supports or rules out 0.175 mm in a real cube (`MAGNET_POCKET_WALL_FINDINGS.md`). P-67 (3) names no number; the 0.4 mm comes from the text of U1.

### 1.2 What was the user told?

| Date | Words | Where |
|---|---|---|
| 2026-11-21 | "both magnet groups fit the CAD"; question 3: "Is real-mechanism fit required for G1? Recommended: yes, as a criterion for any new candidate". Answer: "all approvd" | `DECISIONS_2026-11-21.md` lines 14 and 32; P-67 |
| 2026-11-22 | "At L0's exact positions the corner magnets have a **0.175 mm wall against 0.4 mm**." Default taken: "report both misses, and require fit only of the configuration taken to a scored pre-registration" | `PART_G_FINAL.md`, U1; P-69. The answer was "Can you just begin"; the main session read it as accepting all defaults |
| 2026-11-25 | L0 is recommended because "it adds ... no core-magnet fit shortfall". The corner wall is not mentioned | P-83 |
| 2026-11-26 | pre-registration, G1 report and sign-off: nothing | P-91, P-92, P-95 |

So the number stood in a document given for decision, once. The first line above was too favourable, and at the choice of M7 and at the sign-off the open miss was not repeated (`FACT` for the files; what was said in the conversation I cannot see).

### 1.3 Was the condition due for M7?

**Reading 1, it was due:**
- P-69 says without restriction: "require fit of the configuration taken to a scored pre-registration". M7 is such a configuration.
- The miss named in U1 is the one of **L0**, and L0's magnets are M7's magnets. No other arm is needed for it to apply.
- The outline from which M7's pre-registration was built has a section "Fit status (U1)" and an open question Q10 for the user. Both are gone in M7's text, without a reason. The same text does explain why another Part G condition does not apply (line 173).

**Reading 2, it was not due:**
- P-67 (3) speaks of "any **new** candidate"; M7 keeps M5's magnets, and M5 had been pre-registered before this rule.
- U1 is part of the plan for Part G. P-83 left Part G's arms aside, and the outline is called superseded for them.

`INFERENCE`: **reading 1 is clearly stronger.** M7 had a new shape and needed its own pre-registration, P-83 itself calls it a candidate, and reading 2 is written down nowhere; it can only be built afterwards. The exact wording to use is therefore "a step that was agreed, was left out without a recorded reason", not "a rule was broken knowingly".

### 1.4 Consequence

- **Simulated results: none depends on it.** `FACT`: the magnets have no collision shape, and the wall only fixes their positions. The CAD is used nowhere in G1 or later.
- **If the magnets were moved to keep 0.4 mm in the CAD piece,** the distance between facing magnets would grow from 0.85 to about 1.05 mm. My own small calculation gives about 16 % less pull. `INFERENCE`: this lies inside a case that G1 tried and passed (magnet strength x 0.67, one seed for each test). It is a hint, not a proof for the moved layout.
- **What it limits:** nobody may say that M7's magnets, where they are, have been shown to fit into a real cube with the wall that the project had asked for. That they lie inside the CAD piece is shown for the slightly longer 4 x 3 mm magnets.

| Text | Judgement | Proposal |
|---|---|---|
| `PHASE_1_M7_PREREGISTRATION.md` line 112, "the magnets keep the 0.4 mm wall" | true for the simulated piece, **misleading without that word** | frozen, stays; the addendum explains it |
| P-84 and D15 README line 34, the same statement | D15 says "inside the piece solid"; P-84 does not say which piece | one sentence in the new row |
| `G1_REPORT_M7.md` section 3 (12 limitations) and section 6 ("torque, clearance and edge are uncalibrated") | **incomplete** | **addendum as item 13 in section 3.** There is a precedent: item 12 was added after the sign-off with the user's approval (P-99). It needs a row and the user's yes |
| `G7_TECH_REPORT_DRAFT.md`, model section (lines 73 to 75) | incomplete | one sentence |
| `README.md` lines 111 to 112 | not wrong ("Among them") | adjust the count if item 13 is added |
| `VALIDATION_PLAN.md`, G1 | not wrong; it points to section 3 of the report | nothing |
| `DECISIONS_2026-11-21.md` line 14 | too favourable; corrected one day later by U1 | nothing; history |

Proposed item 13: *"Addendum: the fit of the magnets in a real piece was not settled. At M7's positions the wall over the corner magnets would be 0.175 mm in the one CAD mechanism examined, against the 0.4 mm of the simulated piece. A decision agreed in P-69 (move the magnets, or justify a thinner wall) was not taken before the scored run. No simulated result depends on it."*

## 2. A2: the start "B1c"

- `FACT`: three rows ask for a re-validation in the style of G2: P-160 ("Fix the offset, then re-validate"), P-163 ("still needs its own pre-registration and approval") and P-164 (7) (draft in parallel). The draft (`PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md`) says "NOT DECIDED". No run and no row that drops it.
- `FACT`: G2 passed with the start B0. G4's programs use B1c (`handoff.py` lines 3 and 4). The G4 candidate text names B1c (lines 474 and 1306) and says that it lies outside one of the tests, but not that no gate has tested it.
- Evidence so far, all unscored: 38 of 38 against 33 of 38 on the same starts (P-163), 0 of 68 later starts of handoff tests and tours failed (D31). In the same narrow start range B0 also had 0 of 120, so B1c is not shown to be better there, only not worse. In the wider start range of G3, 12 of 140 starts did not count, the same ones as with B0.
- **Addition:** the use was visible to the user. P-168, which he approved, names B1c in its condition. Visible use is not the same as a decision to drop the re-validation.
- `INFERENCE`: G4 is not invalid. Its scored tours all begin with B1c and so test it, but only for G4's starts (within 1 mm and 1 degree) and only as part of a whole tour.

**Sentence for G4's text** (section 2 and limitations): *"Each tour begins with the start sequence B1c, not with the start B0 that passed G2. B1c was checked only in unscored runs; the separate re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out. This scored run tests B1c for G4's start range only."*
A row should then close the point: either the re-validation is dropped with this reason, or it is done.

## 3. One sentence each for the user

- **A1:** "Before the scored G1 run we had agreed to settle whether the magnets fit into a real cube piece with enough wall; this was left out: in the one CAD model we examined the wall over the corner magnets would be 0.175 mm instead of our own target of 0.4 mm, which changes no simulated result but should be added to the G1 limitations."
- **A2:** "All G4 tours begin with an improved start sequence that has worked well in unscored tests, but the separate re-validation we had planned for it was never done, so G4's text must say so."

## Not checked

The CAD file itself (not opened; no new measurement); what was said to the user outside the files; whether 0.175 mm can be made or lasts; the pull with the project's own force table; findings A3 and B1 to B11.
