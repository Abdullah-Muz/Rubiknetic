# D47 step 24: result of R6. ALL ACCEPTED AND GOOD (three of three)

**DEVELOPMENT; UNSCORED; simulated pictures; one trial, 2026-12-27, 10:19 to 10:45 local time.** Approved by the user in P-254. Rules: `STEP24_R6_PROTOCOL.md`; program `c01e557a`. Data as the program left them: `results_step24_r6.json` and `out/R6/` (`a7849ede`). Read by a second reader on 2026-12-27: agreed (`docs/REVIEW_RESULTS_2026-12-27.md`, `30384ac5` on `g4-decision-audit`; P-275). (Until 2026-12-30 this line said "not read yet".)

## 1. What may be said

> In simulation, with the cameras moved a little (at most 1.5 degrees and 1.5 %), checker d5 accepted three calibrations out of three from rendered pictures, and all three placed the cube correctly to within 0.35 mm. One program carried all three through by itself.

**No rate follows.** Three out of three is compatible with a true rate of refusals of up to 63 % (one-sided 95 %). By the table fixed beforehand, planning of the large test S8a goes on; S8a itself is not approved.

**To be said with every report** (protocol, section 1):
1. R1 was **not passed** (P-237). d5 is the **third development** after that result had been seen, and would accept R1.
2. R5: accepted and good once; one camera moved on purpose was noticed. A pass there was expected in about 9 of 10 cases. For R6 three of three was expected in about 73 % (`INFERENCE` of the protocol).
3. The **size of the cube came out 0.25, 0.23 and 0.26 % too small**, as in R1 and R5, although the arm is exact. The cause is unknown. d5 refuses above 0.5 %.
4. The pose lists were checked beforehand, for the planned place of the cameras; the result holds only for such lists.
5. Arms: not measured, exact in the simulation.
6. The first poses shown again had nothing to find: 32 of 32 pictures the same bit for bit in every setup.
7. The plan's 1 mm line for each camera no longer decides (P-247). **Accepted setups that break the old camera lines: 0 of 3.** Largest error of a camera's place: 0.61 mm.
8. The 2 to 5 degrees and per cent of S8a were not tried and not looked at.
9. No gate item is met; S1 of the plan is not passed by this.

## 2. Values

| | Limit | Setup 0 | Setup 1 | Setup 2 |
|---|---|---|---|---|
| Outcome | | PASS | PASS | PASS |
| place of the cube within 120 mm | 0.35 mm | 0.032 | 0.043 | 0.038 |
| stickers, mean shift / rest | 3 / 0.5 px | 0.06 / 0.03 | 0.08 / 0.04 | 0.05 / 0.03 |
| outline of the robot, 99 % | 2 px | 0.07 | 0.12 | 0.06 |
| largest error of a camera's place (decides nothing) | | 0.52 mm | 0.45 mm | 0.61 mm |
| poses replaced because of contact | | 5 | 1 | 5 |

The older checker d3, printed beside it, refused all three good setups ("camera uncertainty above the S1 lines"). It decides nothing.

## 3. The run

22.8 minutes of steps, 25.5 by the clock, one start; no step lost, repeated or failed; no repair; no file changed after it was saved. About 7.6 minutes per setup.
**What else ran:** in Linux nothing else, before and after. **The look at Windows' own programs that the run card asks for was not made before the start and right after the end;** that is a gap of the main session. It could affect the times, not the verdicts.

**Changed by the second reader's looks between the user's yes (page `65008682`) and the first picture:** a sign of life and what happens if it fails; which stops count as failures; two checks of R5 taken over (cameras differing between parts, pictures shown again); an outcome for every end, also for a verdict without a score; closing by hand; "not now" and commits count no start; retries if a file is held for a moment; a person looks for other projects before and after. None touched d5, the lines, the setups, the lists or the outcomes (protocol, section 10).
