# D47: judge the camera uncertainty at the cube (candidate for S8a; not part of R1b)

**`PROPOSAL`, 2026-12-24. Not approved, not used in R1 or R1b.** Moved here from option (e) of `STEP20_NEXT_STEP_OPTIONS.md` so that the two questions stay apart.

- **What it is.** d3 refuses if a camera's own uncertainty is above the S1 lines. Here only the uncertainty of the place of the cube, seen by all cameras together, would refuse. The other
  tests of d3 stay. The camera lines stay as lines of the score, not of the decision.
- **Why for S8a.** At S8a every rig would need 160 poses (the coordinator's estimate: 10 to 13 hours in all), and a refusal in 1 of 4 rigs would hurt. What S1 is needed for is the cube.
- `FACT` In R1 the cube was right to 0.024 mm although d3 refused; the camera errors were 0.59 mm (camera 0), 0.04, 0.04 and 0.16 mm (camera 3, the one that caused the refusal).
- `FACT` It is weaker: on the 78 bad synthetic rigs of step 19 it would accept 8, all from narrow pose sets, with cube errors of 0.03 to 0.25 mm. d3 accepted none.
- `FACT` It cannot be tested on R1 or on those 78 rigs any more: they suggested it. It needs its own protocol, new rigs and new pictures.
- Open before a decision: does the place of the cube stay right outside the region of the calibration poses, and which line (0.35 mm now) fits the budget of S8a?
