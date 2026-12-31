# N1: three routes to a G6 result, and which of them can close the gate

> **Changed by draft v3.1 (2026-12-22, after the closure review).** The step "start reading" below used two processes, one that reads and one that runs
> the tour. That could hide a reset and is **withdrawn**: reading and tour share one simulation (v3.1 §3.3). A wrong reading is a counted failure and is
> never refused or redrawn (v3.1 §3.2). The other leaks are closed in v3.1 §3.4. The comparison of the three routes stands.

2026-12-22. UNSCORED; PROPOSAL; the user decides (draft v3, V3-1). Answers finding N1 of `REVIEW_DRAFT_v2_INDEPENDENT.md`. Code was
read; nothing was simulated or rendered.

## Answer

**Recommended: route 1, show the scramble on the simulated stickers, and let the registered runs wait until G5 has passed.** Painting
alone does not close G6. Neither does waiting for G5 alone. Both are needed, because the gate says "System observes, plans and
executes through robot contacts only". Until then only cheap preparation solves run.

## The problem

- In draft v2 the scramble exists on paper only. The simulated cube starts solved and ends scrambled. A robot that never looks at the
  cube passes every hypothesis (`FACT`, v2 §1.1).
- If G5's camera were added to that design, it would see a solved cube at the start and a scrambled cube at the end. The gate item
  would still fail, and the long runs would have to be repeated (`INFERENCE`; I agree with the review).

## Can sticker colours be set per piece? Yes, but not in the model the tours use

- `FACT`: `add_stickers` (`experiments/D18_two_arm_m7/two_arm.py:195-217`) gives every outward face of every piece its own tile, a
  separate geom named `<piece>_st<face>` with its own `rgba`. 54 tiles, no contact (`contype` 0), no mass.
- `FACT`: `experiments/D27_colour_reader/render.py:53-66` (`recolour`) already sets these colours one by one, so that a home cube shows
  `random_scramble(20, seed)`, on the G2 two-arm scene. G5's early pictures were made this way.
- `FACT`: **the G4 tours have no stickers.** `experiments/E8_scored_g2/trials.py:80` (`configure`, a G4 controller path) sets
  `STICKERS = False`, and `seq_tour.run` calls it. The review's idea of painting "when the model is built" therefore does not work as it stands.
- `FACT`: identical final `qpos` with and without stickers was recorded for one U turn (P-110, D18 README), not for a tour.
- `PROPOSAL`: do not touch the physics model. Build a second model of the same scene with painted stickers in a separate process (as D27
  does), copy `qpos` into it, and render from that. Tiles are geoms without joints, so `qpos` has the same layout (`INFERENCE`; check
  `nq` at the first use). The pose log of `POSE_LOG_PATCH/` saves `qpos` at the start, after each turn and at the end.

**Is a painted cube the same as a scrambled one?** In this model, yes (`INFERENCE` from code). All 26 pieces have the same shape and mass
(`m1_model.py`, one mesh, one mass). All corners carry the same three magnets and all edges the same two (`magnets.py`, `layout`), and the
arrangement looks the same when a corner is twisted or an edge is flipped. Pieces differ only in name and colour. A real cube has wear and
tolerances that are not modelled; this stays a stated limit.

## The three routes

| | 1. Scramble shown on the stickers, read by camera | 2. Wait for G5, design unchanged | 3. Narrower result |
|---|---|---|---|
| What it is | X is painted at set-up. A camera reading of the start gives the state; the solver and the planner use only that reading. The end is read again and recomputed from the piece poses | G6 v2 as it is, started after G5 | G6 v2 as it is, started after G4 |
| Needs | G4 signed off; G5 passed (its reader); pose log; painted camera model; a start-reading step; new wording; G-1 and G-31 changed by the user | G4 and G5 signed off | G4 signed off |
| New work | code, listed below; no G4 frozen file | none | none |
| Extra machine time | small per solve: pictures and reading. View 2 adds arm moves; not estimated | G5's own 115-151 h for S7 and S8b plus up to 53-70 h (G5 draft v2.1 §6.3), needed for route 1 too | none |
| "System observes" | **met**, if the plan uses only the reading | **not met**: the camera sees a solved cube at the start | **not met** |
| Pass line, "verified solved states" | **met in simulation**: one colour per face at the end, from poses, two scorers and a camera reading | not met literally | not met literally |
| Can close G6? | **yes**, if the user accepts the painted start as a legal scramble | **no** | **no** |
| What we may say | "Two simulated arms read a scrambled cube with cameras, planned from the reading and solved it by contact, in k of N registered solves" + the G4 scope words | "k of N colour-solved (recoloured start)" | the same as route 2 |
| What we may not say | anything about a real robot; that the robots made the scramble | "solved a scrambled cube"; "G6 passed" | the same as route 2 |

**A fourth idea, for completeness:** the robots scramble the cube themselves, as G5 does with three turns. For a random state this doubles the
length of every solve to about 200 operations. Not recommended.

## What route 1 still needs

1. **Start reading.** Proposed: a first process builds the start scene from the trial's seed exactly as the tour does, renders, reads and
   stops. Then the solver, the planner and the compiler work from the reading. A second process runs the tour. The start poses of both
   must be equal bit for bit; if not, the trial counts as a failed solve. This needs no change to `seq_tour.py`. `ASSUMPTION`: the start
   scene is repeatable (the bitwise re-run tests this).
2. **Hidden faces.** One view may not show all 54 stickers. G5 then turns the cube once for a second view. How arm A gets back to the
   standard start grasp is an open question in G5 too (`D59` README, point 1). **This is the largest unknown.** A start that is not read
   as KNOWN is a failed solve, not a reason to look at the simulator.
3. **Isolation.** Solver and planner get only the reading. X stays with the verdict. G5 draft v2.1 §2.5 says that runtime code sees the
   colours physically on the cube. With paint these colours show the scramble, so the rule holds; its paragraph on recoloured runs must be extended.
4. **Plans cannot all be registered in advance.** They follow from the readings. What is registered: the draws, the seeds and the code
   hashes. Each plan and its reading are hashed before the tour starts.
5. **Wording and verdict.** `REPORT_WORDING` (its method sentence and `gate_status`) describes the paper scramble and would be false here.

## Why this order

- G5 is needed for the gate in any case. The only expensive G6 parts are the registered blocks: 9.8 days at quiet speed, 18.6 days at 1.9
  times slower (draft v3 §6.1). Running them before the design can close the gate means paying twice.
- Preparation solves are cheap (1.2 to 2.0 days at quiet speed). They test length, memory and repeatability, and need no camera.
- **If G5 fails or the user wants an early number,** route 3 is the honest fallback. G6 then stays open, and the report says so.
