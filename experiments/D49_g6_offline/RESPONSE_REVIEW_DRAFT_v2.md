# Response to the independent review of draft v2 (N1 to N11)

2026-12-22, branch `g6-offline-tools`. Review: `REVIEW_DRAFT_v2_INDEPENDENT.md` (`9318b204`), not edited. I checked each finding in the source
files. No simulation, compile, render or replay. Changes are in `PHASE_6_G6_PREREGISTRATION_DRAFT_v3.md` ("v3"); v2 is unchanged.
Labels: `FACT` = read in a file or recomputed by me; `INFERENCE`; `PROPOSAL`.

**Result: all eleven findings are accepted. Three are accepted with a correction:** N1 (painting the model as proposed does not work as it stands),
N2 (nothing is needed before the G4 freeze) and N4 (three trial solves instead of one).

| Id | Verdict | Where answered |
|---|---|---|
| N1 | accepted, one correction | v3 §3, `N1_ROUTES_TO_A_G6_PASS.md` |
| N2 | accepted, urgency disputed | v3 §4.3, `POSE_LOG_PATCH/` |
| N3 | accepted | v3 §6.3 |
| N4 | accepted, one rule changed | v3 §5.3 |
| N5 | accepted | v3 §7 |
| N6 | accepted | v3 §6.2 |
| N7 | accepted | v3 §5.2 |
| N8 | accepted | v3 §2 |
| N9 | accepted | v3 §6.1, §6.2 |
| N10 | accepted | v3 §4.1 |
| N11 | accepted, item 2 extended | v3 §8 |

## N1: no route to a sign-off. Accepted.

- `FACT`: v2 lines 348-354 say that G6 cannot be signed off on this design. The older outline had a camera stage (S4, line 368); v2 does not.
- `FACT`: the adapter gives the executor the seed, the hold and the plan. No hypothesis needs a look at the cube.
- `INFERENCE`, agreed: adding G5 later does not repair a scramble that exists on paper only.
- **Correction.** The review proposes to paint the stickers when the model is built and did not check how colours are stored. `FACT`: they can be
  set for each sticker, and `D27_colour_reader/render.py:53` already does so. But the G4 tours have **no** stickers:
  `E8_scored_g2/trials.py:80`, a controller path, switches them off. I propose a second model for the pictures and leave the physics model alone.
- **Addition.** Painting alone is not enough either. The plan must come from a camera reading, so G5 is needed too.

## N2: the solved state cannot be recomputed. Accepted; the urgency is disputed.

- `FACT`: only labels are stored. I listed the fields of a PR2 record: the only pose field is `phase_end_core_pose`. The trace row holds the core
  position (`handoff.py:182-186`). No file holds the other pieces.
- **Small correction:** the cube is read more often than once: when the arm is built, at t0, three times per turn and at the end. All
  readings use the same code and only labels survive, so the finding stands.
- **Disputed: "decide before the G4 freeze".** `FACT`: the executor reads the cube through one method. The G6 adapter, which is not frozen, can
  wrap it in its own process. The patch changes 0 of the G4 frozen paths (tested against the list in `run.py`). It can be applied after the freeze.
- G4's own scored records keep the gap. A later replay can close it for single tours if it matches bit for bit.

## N3: the one-job rule blocks every stage. Accepted.

`FACT`: P-201 (3) says one MuJoCo job at a time; P-218 (1) lifts this for PR3 only; `S1_PILOT_PLAN.md` S-8 forbids a start beside any other
MuJoCo job; `g6_compile.py:89` (`G4_JOB_MARKERS`) and `s1_compile.sh` (`JOB_RE`) look only for this project's program names. Text and code differ. v3
proposes a row like P-218 with four conditions. The user must decide.

## N4: the stops do not protect stage R. Accepted with a change.

- I recomputed the figures with my own formulas (exact binomial): at 4.53 % a long solve passes 1.0 % of the time and 30 give 0.3 passes; at
  5.17 % the S1 line stops 66 %; G-29 stops 22 % at 3.82 % and 48 % at 5.17 %. All agree.
- The stop after 10 failures is adopted. It would stop wrongly 8 % of the time at 1.51 % and 27 % at 2.10 %.
- **Change:** the review asks for one passing long preparation solve. With a single attempt that would stop a system at PR2's rate 78 % of the time.
  v3 allows up to three attempts (47 %).

## N5: right numbers, wrong moment. Accepted.

Recomputed: 0 of 846 gives 0.35 %, 83.7 % and 70.4 %. PR3 passes with 33 or 58 %; PR3 and 20 clean scored tours with 14 or 38 %. D10 by hold: 4 of 64
for one-layer, 2 of 52 for two-layer receives (`RELIABILITY_UPDATE_PR2_FINAL.md:112`). Core rotation of the 30 one-layer turns: mean 0.75°, largest
1.56°. I did not repeat the fitted tail (0.3 to 1.8 % per turn); v3 names it as the review's.

## N6: a slow host creates failures. Accepted.

`FACT`: `g6_exec._cap_ok` adds the "busy" estimate (0.057) for the next trial. Recomputed: 23 trials start and 7 do not. v3 sizes the cap at the slowest
accepted speed. A test shows that all trials then start, without a code change. The strict count stays; passes over started trials stand beside it.

## N7: restarts. Accepted.

`FACT`: `g6_exec.execute` puts every trial without a record on the list of each new start; `MAX_STARTS` is 6. `h1_report` lists earlier attempts only for
passing solves, and k of N has no separate count. v2 §7.3 is wrong while a run can still be resumed. v3: k₁ beside k; gate item 4 only
from a first attempt; several lists and all preparation solves reported together. The counts are not in the code yet.
Rule G-24 (iv) b is still off (`g6_rerun.py:110`); five stale places in v2 confirmed (lines 60, 432, 601, 714, 765).

## N8: missing outcomes. Accepted.

`FACT`: v2 covers PASS and FAIL; INCOMPLETE is only in the register (U-5); a failed scored run is nowhere. v3 §2 has both tables. It also says that the
file `PILOT_DONE` does not prove that PR3 has ended.

## N9: machine time never totalled. Accepted.

Recomputed: 980 and 1,942 simulated seconds per solve; PR2 22.7 h of wall time at 0.061. v3's total is 11.0 to 11.8 days at quiet speed and 21.0 to 22.5 days at
1.9 times slower. The review gives 11 and 21 days for its smallest sizes. The small rest comes from S2, dropped here, and from up to three long
preparation solves. v3 adds a compile table and two compile caps.

## N10: S2 tests almost nothing. Accepted.

`FACT`: the command line does not use the G6 adapter, so `G6_RECOMMENDATIONS_2026-12-22.md`, G-13 ("checks plan, adapter and record") is wrong about the adapter.
v3 drops S2 and adds two long plans to the first compile test: 4.7 to 6.3 CPU-h together, inside the 9 CPU-h cap.

## N11: contradictions. Accepted.

1. Confirmed: `recolour.py:66` says "the executor receives X"; the adapter never passes X.
2. Confirmed: `s1_compile.sh:64` tests the PR2 marker. **Extension:** do not point it at PR3's marker. That file can exist while PR3 still
   runs. It must test the G4 sign-off.
3. Confirmed: the correct lines are 97 and 98.
4. Confirmed (`G6_FOR_THE_USER.md:84` against `:113`; `:52` still leads with 0.5 %). Not rewritten now; it follows the decision on N1.
5. P-217 and P-218 are used in v3.
Seeds: only 52000-52099 are in the registry (`seed_audit.py:158`). v3 asks to reserve the whole block (V3-10).

## Not checked

- PR3 (nothing under its `run/` or `logs/` was opened), the G4 scored list, the old test suites.
- Whether a full tour repeats bit for bit, with or without the pose log; whether both models have the same `qpos` layout.
- The review's search of all branches for seed overlaps, and its statement that no hidden path leads from simulator state to the planner.

Tests run: `test_d49_prereg_draft_v3.py` 9 passed (recomputes every table of v3, checks citations, the unchanged v2 and that the patch
touches no frozen path); `test_d49_pose_log.py` 20 passed in a scratch copy with the patch applied.
