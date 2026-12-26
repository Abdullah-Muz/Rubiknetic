# Texts that name gaps: proposed replacement sentences

2026-12-26. `PROPOSAL`: nothing here has been changed in any of these texts, and nobody has decided on it. P-239 asks that texts naming clearances be corrected; the list is section 7 of `experiments/D62_g4_repairs/CLEARANCE_REMEASURE.md` (branch `g4-repair-design`). Lines and quotes: `main` at `2b71c7e6`.

Three facts carry all corrections (`FACT`, measured 2026-12-24 for the 28 plans of D10, PR2 and PR3):
- The planner finds every collision, but its gap values can be too large: in the 28 plans 10.3 mm was stored as 16.3 mm, and 23 to 50 mm often as "60 or more".
- Measured once more on 2026-12-26 with the programs of this folder: the same values for all 28 plans. The values include the hull that the planner adds around each finger. Without it the three transits at the table have 13.4 mm instead of 10.3, still below 15; the ten between the arms have 15.8 mm instead of 14.3, above it.
- Only the 28 plans were measured again. For other plans the correction can only say "as the planner measured it".

## 1. To correct

**1. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md:457`** (row 2 of the table)
- Now: "every op of every scored plan passes `compile.py`'s static checks (recorded clearances, checked in scored mode, §3.3 (2)); executed with no judged contact"
- New: "every op of every scored plan passes `compile.py`'s static checks (no collision; its clearance values can be too large, P-239); the real gaps of every scored plan are measured before the freeze with `experiments/D64_scored_plan_checks/gap_check.py` and reported beside the planner's limits, §3.3 (2); executed with no judged contact"

**2. The same file, `:484`**
- Now: "(depth-first over A's IK branches with unwound ±2π variants, 15 mm transit / 10 mm carry thresholds)."
- New: "(depth-first over A's IK branches with unwound ±2π variants, 15 mm transit / 10 mm carry thresholds, applied to the compiler's own clearance values, which can be too large, P-239)."

**3. The same file, `:592-596`** (§3.3 (2))
- Now: "In scored mode `load_trials` checks every hashed plan: each op's recorded clearance (`chosen.clear_m`, per class) against `compile.py`'s 15 mm transit / 10 mm carry thresholds (§2), and each op's edge (`plan.from`/`plan.to`) against the allowed set of §3.1; one check id per claim."
- New: "Before the freeze the real gaps along all paths of every hashed plan are measured with `experiments/D64_scored_plan_checks/gap_check.py` (P-239); its result names the hashes of the plans, the planner and the scene and is a hashed artifact. The clearances recorded in the plans (`chosen.clear_m`, per class) are the compiler's own values, can be too large and are not used as evidence. A plan with a real gap below a limit is treated as decided in ⟦FILL: DECISION_LOG row⟧. Each op's edge (`plan.from`/`plan.to`) is checked against the allowed set of §3.1; one check id per claim."
- The options E1A, E1B and E1C in `docs/G4_FREEZE_EDITS_PROPOSAL.md` (branch `g4-freeze-r3`) rewrite the same place. E1A lets the start check read the stored values (`score_m` of at least 15 mm). `FACT`: the three transits at 10.3 mm pass such a check. If E1A is chosen, its text needs the addition: "This check reads the compiler's own values, which can be too large (P-239); the real gaps are in the result of `gap_check.py`."

**4. The same file, `:367-368` and `:559-560`** (the excluded carry)
- Now: "rank 8's static no-hull stand clearance 0.9-1.2 mm on all 13 compiled paths" and "0.9-1.2 mm on all 13 compiled paths, D35 §2"
- New, both places: "0.9-1.2 mm on all 13 compiled paths as D35 measured it; the three of them in the D10 plans have 0.6 mm really, P-239"
- Lines 487 and 1470 name only the limit of 10 mm. They stay.

**5. `docs/G7_TECH_REPORT_DRAFT.md:280`**
- Now: "Its thresholds are 15 mm for transits and 10 mm for carries."
- New: "Its thresholds are 15 mm for transits and 10 mm for carries, as the compiler measures them. Its measurement finds collisions but can overstate a gap: measured again, 13 of the 221 transits in the 28 pilot plans lie below the limit, the smallest at 10.3 mm; none touches (P-239). These gaps include a hull around each finger that the simulation does not have; without it three remain below it, at 13.4 mm."
- Line 274 names only the limit of the stand gate. It stays.

**6. `experiments/D26_handoff_pilot/README.md:452-453`** (wrong as it stands)
- Now: "Minimum clearance on the transit: 19.1 mm (robot–cube with the straddle; 29.3 mm with the one-layer hold). Arm–arm ≥ 60 mm, self ≥ 26.9 mm."
- New: the same text, followed by: "*Correction (P-239):* arm–arm is not ≥ 60 mm. The contact list that was read here leaves out near parts. In the compiled G4 plans the same transit has 29.0 mm (one layer) and 28.4 mm (two layers)."

**7. The same file, table at `:545-550`**, below the table
- New line: "*Note (P-239):* the values are those of the planner's contact list and can be too large; '≥ 60 mm' means only that the list named no nearer part. The path of this very tour was not measured again."

**8. `experiments/D28_g4_planner/README.md:72`**
- Now: "(tour_plan transits, 15 mm; carries, 10 mm; turn_plan for the ±y turn poses; J7 sweeps as D22)."
- New: "(tour_plan transits, 15 mm; carries, 10 mm, both as this compiler measures gaps, which can be too large, P-239; turn_plan for the ±y turn poses; J7 sweeps as D22)."

**9. The same file, `:103-104`**
- Now: "smallest recorded pose clearances (D22 criterion >= 0): arm-arm 9.2 mm, self_A 16.1 mm, robot-cube 10.5 mm, sweep 14.7 mm"
- New: the same text, followed by: "*Note (P-239):* recorded by the compiler; these 100 plans were not measured again. In the 28 pilot plans the smallest real values are arm-arm 9.1 mm, robot-cube 9.9 mm and turn sweep 12.9 mm."

**10. `experiments/D22_face_reach/README.md:97`**
- Now: "In the tours, arm–arm clearance over the whole sweep is ≥ 28 mm and robot–table clearance is ≥ 60 mm."
- New: the same text, followed by: "*Note (P-239):* read from a contact list that can leave out near parts; not measured again."
- Line 163 (18-23 mm between closed grippers): the same note.

**11. `experiments/D35_stand_gate/README.md`, before the table of section 2 (`:44`)**
- New line: "*Note (P-239):* these values come from the planner's contact list. Measured again in the 28 pilot plans: 0.6 mm instead of 0.9 to 1.2 mm for rank 8; 12.1 mm at arm A's open grasp holds. The outcome of the gate does not change. The other values were not measured again."

**12. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`, §12 (limitations)** (new, not on the list of D62)
- New line: "After every turn arm B's open fingertips pass the cube's edge with 2.2 mm to spare by geometry, less than the hand's largest following error in a turn (2.7 mm in PR3). Neither the compiler nor the records show whether a fingertip brushes the cube there; no cubie rotated by more than 0.06 degrees during a roll back in PR3 (`experiments/D64_scored_plan_checks/README.md`, section 6)."

## 2. To leave as they are

| Text | Why |
|---|---|
| `docs/VALIDATION_PLAN.md:77` | says "collision-checked" and names no gap; collisions are found |
| `docs/DECISION_LOG.md:267` (P-188) | rows are not rewritten; P-239 is the correction |
| `docs/G7_TECH_REPORT_DRAFT.md:261` | says "collision-checked"; holds |
| `experiments/D26_handoff_pilot/README.md:461`, `experiments/D33_edge_precheck/README.md:21` | 13.3 and 9.1 mm hold |

## 3. Before anyone copies these sentences

- Branches change some of these files (the freeze patches change the pre-registration candidate). Line numbers must be looked up again there, and the frozen patches made again if their surroundings change.
- `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` is reviewed text. A change needs its own look by the reviewer.
