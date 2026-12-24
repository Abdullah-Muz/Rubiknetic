# Texts that name gaps between the arms: what is corrected, what still has to be

2026-12-24. Reason: P-239. The planner's stored gaps can be too large; collisions are found, no planned path of D10, PR2 and PR3 touches, no verdict changes. Source: `experiments/D62_g4_repairs/CLEARANCE_REMEASURE.md`, section 7 (`g4-repair-design`, `228aa114`).

**Corrected on this branch** (notes with date, old numbers left standing; none of these files is on a frozen list): the READMEs of `D22_face_reach`, `D26_handoff_pilot`, `D28_g4_planner` and `D35_stand_gate`.

**Still to do, not on this branch** (`PROPOSAL`; new words in the last column):

| No. | Branch, when | File and line | Words |
|---|---|---|---|
| 1 | `g7-techreport-update` | `docs/G7_TECH_REPORT_DRAFT.md:386` | after "15 mm for transits and 10 mm for carries": "**as the compiler measured them; its stored gaps can be too large (P-239). Measured again, 13 of 221 transits of the pilots lie below 15 mm (smallest 10.3 mm); no path touches**" |
| 2 | the same | `docs/G7_TECH_REPORT_DRAFT.md:380` | after "removes rank 8": "(its real gap in D10's plans is 0.6 mm, P-239)" |
| 3 | freeze series on `g4-freeze-r3`, own patch, reviewed | `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md:457` | "(recorded clearances, checked in scored mode, §3.3 (2))" becomes "(no collision; the stored clearances can be too large and are not a proof, the real gaps are measured separately before the freeze, P-239)" |
| 4 | the same | the same file, `:484` and `:593-594` | add: "These are the compiler's own values. Beside them the report gives the gaps measured with `clearance_remeasure.py`." **What happens to a plan below 15 mm has to be written here before the scored plans are measured** |
| 5 | the same | the same file, `:367` and `:560-561` | "0.9-1.2 mm on all 13 compiled paths": add "(as D35 measured it; 0.6 mm in D10's plans when measured again, P-239)" |
| 6 | the same patch series | line numbers above are those of `main` and `g4-freeze-r3`; on `g4-freeze-prep` 388, 486, 513, 590, 624 | the draft patch RW9 on this branch (`experiments/G7_techreport_checks/drafts/`) changes line 457 too and must be built again after No. 3 |
| 7 | `g7-repro-guide` | `docs/REPRODUCE.md:1020` | after "0.865 to 1.226 mm": "(P-239: the list behind these values can miss near pairs; 0.6 mm in D10's plans)" |

**Left as they are:** `docs/VALIDATION_PLAN.md:77` ("collision-checked") is right as long as no "15 mm" is added; `docs/DECISION_LOG.md`, P-188, is corrected by P-239; `D33_edge_precheck/README.md:21` holds, and its line 52 only quotes D35;
dated working papers (`G4_FREEZE_STATUS_2026-12-11.md`, `G4_OPEN_DECISIONS_2026-12-12.md`, `G4_PREREVIEW_2026-12-11.md`, `DRAFT_REV3_ADDENDUM_2026-12-11.md`); the filled candidate `PREREG_REV3_CANDIDATE_pr3_pilot_final_v8_filled.md`, which is not in force and will be made again.
`reach.py`, `compile.py`, `transit.py`, `tour_plan.py`, `turn_plan.py` and D33's `precheck.py` are on G4's frozen list and stay unchanged (P-239).
