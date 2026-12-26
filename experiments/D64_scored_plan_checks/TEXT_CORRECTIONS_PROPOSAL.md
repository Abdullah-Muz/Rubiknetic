# Texts that name gaps: proposed corrections, one by one

2026-12-26. `PROPOSAL`: none of these texts has been changed. The list began with section 7 of `experiments/D62_g4_repairs/CLEARANCE_REMEASURE.md` (branch `g4-repair-design`, P-239) and is brought to the form that the independent reader accepts (`docs/REVIEW_D64_GAP_CHECK.md`, section 6, `dda3ecba` on `g4-decision-audit`).

The facts behind them (`FACT`):
- The planner found every collision tried (189 of 189), but its gap values can be too large: 10.3 mm was stored as 16.3 mm.
- Only the 28 plans of D10, PR2 and PR3 were measured again. For other plans the correction can only say "as the planner measured it".
- The real values include the hull that the planner adds around each finger and the simulation does not have. Without it the three transits at the table have 13.4 mm instead of 10.3, still below 15; the ten between the arms have 15.8 instead of 14.3.

## Which can be applied now

| Corrections | File | Kind of file |
|---|---|---|
| 5 | `docs/G7_TECH_REPORT_DRAFT.md` | draft of the public report |
| 6, 7 | `experiments/D26_handoff_pilot/README.md` | record of a finished, unscored experiment |
| 8, 9 | `experiments/D28_g4_planner/README.md` | the same |
| 10a, 10b | `experiments/D22_face_reach/README.md` | the same |
| 11a to 11d | `experiments/D35_stand_gate/README.md` | the same; the evidence behind P-188 (G-1 c). The decision stays |
| 2, 4a, 4b, 12, 13 | `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` | reviewed draft of the pre-registration, not in force |
| 1 | the same | only when D64 is on `main`: it names a file there |
| 3 | the same | **not yet:** it replaces a registered start check, has an open field, and depends on the choice E1 |

- **No file is frozen:** none stands in a `FROZEN_PATHS` list of a runner on `main` (read by `text_corrections.py`), and none is a sign-off page. All are public, because the repository is.
- **The pre-registration draft was reviewed.** A change there needs a look by its reviewer before the freeze.
- **The waiting freeze patches still fit** (`FACT`, tried on copies): on the draft of `g4-freeze-prep` the patches 01R, 04, 05, 09, RW4A, RW7 and RW8 can be applied one after another, with the corrections and without. Merging `g4-freeze-prep` gives no conflict in this file either way. RW4B, the other form of RW4A, was not tried in the row.
- **The filled copies** `PREREG_REV3_CANDIDATE_pr3_pilot_final_v8_filled.md` and `.json` are records of PR3 and stay as they are.

**To apply one:** replace the old text by the new one, exactly as in `text_corrections.json` (the blocks below show the same, without the last line break). Before that:

```
python -B text_corrections.py check --code CODE --ref main --patches origin/g4-freeze-r3 --base origin/g4-freeze-prep
```

Checked on `main` at `c9c098fd`: every old text occurs exactly once.

## The corrections

<!-- corrections: written by text_corrections.py -->
### 1. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

State: **after D64 is on main**. Reader: as it stands. Note: names a file of D64.

Old:
````text
passes `compile.py`'s static checks (recorded clearances, checked in scored mode, §3.3 (2)); executed with no judged contact (§5.2, §5.3)
````
New:
````text
passes `compile.py`'s static checks (no collision; its clearance values can be too large, P-239); the real gaps of every scored plan are measured before the freeze with `experiments/D64_scored_plan_checks/gap_check.py` and reported beside the planner's limits, §3.3 (2); executed with no judged contact (§5.2, §5.3)
````

### 2. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

State: **can be applied**. Reader: as it stands.

Old:
````text
  (depth-first over A's IK branches with unwound ±2π variants, 15 mm transit / 10 mm carry thresholds).
````
New:
````text
  (depth-first over A's IK branches with unwound ±2π variants, 15 mm transit / 10 mm carry thresholds, applied to the
  compiler's own clearance values, which can be too large, P-239).
````

### 4a. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

State: **can be applied**. Reader: changed. Note: the three D10 carries were measured again.

Old:
````text
rank 8's static no-hull stand clearance 0.9-1.2 mm on all 13 compiled paths, the
````
New:
````text
rank 8's static no-hull stand clearance 0.9-1.2 mm on all 13 compiled paths as
    D35 measured it; the three of them in the D10 plans have 0.6 mm really, P-239; the
````

### 4b. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

State: **can be applied**. Reader: changed: the next carry has 22.8 mm, not 31.8. Note: the same, and the range of thresholds.

Old:
````text
0.9-1.2 mm on
  all 13 compiled paths, D35 §2) and edge 6; any threshold in (1.2, 31.8] mm gives the same set (D35 §3). The
````
New:
````text
0.9-1.2 mm on
  all 13 compiled paths as D35 §2 measured it; the three in the D10 plans have 0.6 mm really, P-239) and edge 6; any
  threshold in (1.2, 22.8] mm gives the same set (D35 §3 says 31.8; the next carry really has 22.8 mm, P-239). The
````

### 13. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

State: **can be applied**. Reader: missing in the first list. Note: the stand gate reads the same contact list.

Old:
````text
  fine-sampled path, both depths) is below 10 mm, and records the value per op (D35 §6 item 1). `FACT` (PF
````
New:
````text
  fine-sampled path, both depths) is below 10 mm, and records the value per op (D35 §6 item 1). The clearance is
  measured with the planner's contact list, which can be too large (P-239; 0.86 for 0.61 mm, 31.8 for 22.8 mm); no
  carry of the 28 pilot plans gets another verdict by its real gap. `FACT` (PF
````

### 12. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

State: **can be applied**. Reader: replaced. Note: limitation; put at the end of item 10, because the waiting freeze patches add items 17 and 18.

Old:
````text
    had not run at the freeze"; Rev3 R3-42⟧. `INFERENCE`: a real gripper may behave differently.
````
New:
````text
    had not run at the freeze"; Rev3 R3-42⟧. `INFERENCE`: a real gripper may behave differently.
    After every turn arm B's open fingertips pass the cube's edge with 2.2 mm to spare by geometry (3.3 mm with the
    rounded edges of the simulated cube). The planner does not check this. In the 60 turns of PR3 no fingertip force was
    recorded during a roll back; the smallest gap worked out from the recorded positions is about 1.4 mm.
````

### 5. `docs/G7_TECH_REPORT_DRAFT.md`

State: **can be applied**. Reader: changed: 4 of 205 at the grip depth flown added.

Old:
````text
B receive, A receive and carry. Its thresholds are 15 mm for transits and 10 mm for carries.
````
New:
````text
B receive, A receive and carry. Its thresholds are 15 mm for transits and 10 mm for carries, as the compiler measures
them. Its measurement found every collision tried (189 of 189) but can overstate a gap. Measured again, 13 of the 221
transits in the 28 pilot plans lie below the limit at one of the two grip depths, 4 of 205 at the grip depth flown; the
smallest has 10.3 mm, none touches (P-239). These gaps include a hull around each finger that the simulation does not
have; without it three remain below the limit, at 13.4 mm.
````

### 6. `experiments/D26_handoff_pilot/README.md`

State: **can be applied**. Reader: as it stands. Note: the only text that was plainly wrong.

Old:
````text
    Arm–arm ≥ 60 mm, self ≥ 26.9 mm.
````
New:
````text
    Arm–arm ≥ 60 mm, self ≥ 26.9 mm.
    *Correction (P-239):* arm–arm is not ≥ 60 mm. The contact list that was read here leaves out near parts. In the
    compiled G4 plans the same transit has 29.0 mm (one layer) and 28.4 mm (two layers).
````

### 7. `experiments/D26_handoff_pilot/README.md`

State: **can be applied**. Reader: changed: the carry has 22.8 mm between the arms.

Old:
````text
| −x → +y | n+x:y+y | back and up | 18.6 mm (A against itself) |
| +y → −y | n+x:y+y | back and up | 19.1 mm |
````
New:
````text
| −x → +y | n+x:y+y | back and up | 18.6 mm (A against itself) |
| +y → −y | n+x:y+y | back and up | 19.1 mm |

*Correction (P-239):* these values come from the planner's contact list, which can be too large. In the 28 pilot plans
the carry of this table (A from `n-y` to `n+z`) brings the arms as near as 22.8 mm, not 60 or more. The paths of this
very tour were not measured again.
````

### 8. `experiments/D28_g4_planner/README.md`

State: **can be applied**. Reader: as it stands.

Old:
````text
  (tour_plan transits, 15 mm; carries, 10 mm; turn_plan for the ±y turn poses; J7 sweeps as D22). Pose checks
````
New:
````text
  (tour_plan transits, 15 mm; carries, 10 mm, both as this compiler measures gaps, which can be too large, P-239;
  turn_plan for the ±y turn poses; J7 sweeps as D22). Pose checks
````

### 9. `experiments/D28_g4_planner/README.md`

State: **can be applied**. Reader: changed: "on the same kinds of path", 12.95.

Old:
````text
  robot-cube 10.5 mm, sweep 14.7 mm, finger hull-cube 0.02 mm (grasp contact region). Compile median 799 s (11 workers).
````
New:
````text
  robot-cube 10.5 mm, sweep 14.7 mm, finger hull-cube 0.02 mm (grasp contact region). Compile median 799 s (11 workers).
  *Note (P-239):* recorded by the compiler; these 100 plans were not measured again. In the 28 pilot plans the smallest
  real values on the same kinds of path are arm-arm 9.1 mm, robot-cube 9.9 mm and turn sweep 12.95 mm.
````

### 10a. `experiments/D22_face_reach/README.md`

State: **can be applied**. Reader: changed: 12.95 mm, not "unproven".

Old:
````text
  - In the tours, arm–arm clearance over the whole sweep is ≥ 28 mm and robot–table clearance is ≥ 60 mm.
````
New:
````text
  - In the tours, arm–arm clearance over the whole sweep is ≥ 28 mm and robot–table clearance is ≥ 60 mm.
    *Correction (P-239):* read from a contact list that leaves out near parts. In all 168 turns of the 28 pilot plans the
    arms come as near as 12.95 mm, where that list says 60. `INFERENCE`: the 28 mm are wrong here too. These very tours
    were not measured again.
````

### 10b. `experiments/D22_face_reach/README.md`

State: **can be applied**. Reader: the note is enough.

Old:
````text
3. **Handoff arm–arm clearance with both grippers closed** is 18–23 mm for the COAX handoffs in the tours. With SIDE
````
New:
````text
3. *Note (P-239): the values of this item come from a contact list that can be too large; not measured again.*
   **Handoff arm–arm clearance with both grippers closed** is 18–23 mm for the COAX handoffs in the tours. With SIDE
````

### 11a. `experiments/D35_stand_gate/README.md`

State: **can be applied**. Reader: changed: the other carries were measured too.

Old:
````text
finger-mesh hulls, which are visual-only in the simulation (D33). It is the sim-like measure.
````
New:
````text
finger-mesh hulls, which are visual-only in the simulation (D33). It is the sim-like measure.

*Correction (P-239):* all values here come from the planner's contact list, which can be too large. Measured again in the
28 pilot plans, the carries come as near to the stand as: rank 8 (`n-x → n+y`) 0.6 mm instead of 0.9; `n-y → n+z` 22.8
instead of 31.8; `n-y → n-x` 23.6 instead of 35.2; `n-x → n+z` 26.4 instead of 53.4. The 12.1 mm at arm A's open grasp
hold. The outcome of the 10 mm gate does not change. Edge 6 does not occur in these plans and was not measured again.
````

### 11b. `experiments/D35_stand_gate/README.md`

State: **can be applied**. Reader: line 97 repeats the 31.8.

Old:
````text
  - For carries only, the same holds for any threshold in (1.2, 31.8] mm.
````
New:
````text
  - For carries only, the same holds for any threshold in (1.2, 31.8] mm (really (1.2, 22.8] mm, P-239).
````

### 11c. `experiments/D35_stand_gate/README.md`

State: **can be applied**. Reader: line 157 repeats the 31.8.

Old:
````text
  - Every other allowed motion is ≥ 12.1 mm, and every other carry is ≥ 31.8 mm.
````
New:
````text
  - Every other allowed motion is ≥ 12.1 mm, and every other carry is ≥ 31.8 mm (really ≥ 22.8 mm in the 28 pilot plans,
    P-239).
````

### 11d. `experiments/D35_stand_gate/README.md`

State: **can be applied**. Reader: lines 178 and 179 repeat the 31.8.

Old:
````text
   - Threshold: any value in (1.2, 31.8] mm gives the same result on present data. 10 mm is about 5× the measured
     carry tracking deviation (≤ 2 mm, D33) and well below the next carry (31.8 mm).
````
New:
````text
   - Threshold: any value in (1.2, 31.8] mm gives the same result on present data (really (1.2, 22.8] mm, P-239). 10 mm
     is about 5× the measured carry tracking deviation (≤ 2 mm, D33) and well below the next carry (really 22.8 mm).
````

### 3. `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

State: **NOT YET**. Reader: not yet. Note: replaces a registered start check, has an open field and depends on the choice E1.

Old:
````text
cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). In scored mode
   `load_trials` checks every hashed plan: each op's recorded clearance (`chosen.clear_m`, per class) against
   `compile.py`'s 15 mm transit / 10 mm carry thresholds (§2), and each op's edge (`plan.from`/`plan.to`) against the
   allowed set of §3.1; one check id per claim.
````
New:
````text
cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). Before the freeze
   the real gaps along all paths of every hashed plan are measured with
   `experiments/D64_scored_plan_checks/gap_check.py` (P-239); its result names the hashes of the plans, the planner and
   the scene and is a hashed artifact. The clearances recorded in the plans are the compiler's own values, can be too
   large and are not used as evidence. A plan with a touching path or a real gap below a limit is treated as decided in
   ⟦FILL: DECISION_LOG row⟧. Each op's edge (`plan.from`/`plan.to`) is checked against the allowed set of §3.1; one
   check id per claim.
````

<!-- corrections: written by text_corrections.py -->
## About correction 3

The reader's point: not only E1A but also **E1C, the recommended option**, lets a check read the values stored in the plans ("transit `chosen.score_m` >= 15 mm"; `docs/G4_FREEZE_EDITS_PROPOSAL.md`, branch `g4-freeze-r3`; it is part of patch 01R). `FACT`: the three transits with 10.3 mm pass such a check. Whichever is chosen needs this sentence behind the rule:

> This check reads the compiler's own values, which can be too large (P-239); the real gaps are in the result of `gap_check.py`.

That changes patch 01R and its checksum. It is therefore left to whoever makes the freeze patches.

## Left as they are

| Text | Why |
|---|---|
| `docs/VALIDATION_PLAN.md:77` | says "collision-checked" and names no gap |
| `docs/DECISION_LOG.md:267` (P-188) and P-261 | rows are not rewritten; P-239 and P-265 are the corrections |
| `docs/G7_TECH_REPORT_DRAFT.md:261, 274` | "collision-checked", and only the limit of the stand gate |
| `experiments/D26_handoff_pilot/README.md:461`, `experiments/D33_edge_precheck/README.md:21` | 13.3 and 9.1 mm hold |
