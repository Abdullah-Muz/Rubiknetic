# D80: why practice tour 28135 (TF1) failed

UNSCORED. Written 2027-01-02 from the records; no simulation. Result of the five tours: P-316.

**In one sentence:** the robot handled the planned fault correctly, and much later in the same tour the drop check stopped it although the cube was held firmly: a false alarm.

| | |
|---|---|
| `FACT` the planned fault | operation 7, arm B's fingers stop at 70 mm: refused once, the second try held, as it should |
| `FACT` the stop | operation 27 of 30, handover 15 of 16, "A7d: drop suspected", state UNKNOWN. Five of six turns were done; the largest twist was 1.49 degrees (limit 2.0) |
| `FACT` the cube was held | no unsupported step in the whole tour; arm B's fingers stood at 55.1 mm, a cube's width, before and after |
| `FACT` what the check saw | after arm A's fingers opened it looked four times, 0.15 s each: -0.57, -0.20, -0.05, +0.09 N. It wants 0.11 N. At 0.6 s it may not look again and has to say "drop" |
| `FACT` one look later | 0.60 to 0.75 s after the opening the mean is 0.24 N: enough. From about 1.2 s on it stays near 0.89 N, as after every other release |
| `FACT` the finger rule (way 4) | it worked: it turned two "drop" answers into "look again". It ends at the same 0.6 s |

**Cause.** `FACT`: the time limit of the check (`A7D_HORIZON_S` = 0.6 s in the frozen `seq_tour.py`) was shorter than the time the force needed to settle. `FACT`: before this release the arms pulled against each other with 6.1 N; in the 141 releases of rounds 3 and 4 where this can be measured it was at most 4.4 N. `INFERENCE`: this strain is why the force took so long. It is not the whole story: a release with 4.4 N passed at the first look in round 4, and the release before this one (handover 13, 2.5 N) needed the full 0.6 s. Why the strain was so large, and why it fades so slowly in this tour, is **open**. The planned fault itself lies eight handovers earlier; that it plays a part has not been shown and not been ruled out.

**How often?** `FACT`: with today's check 1 false stop in 100 releases (83 in round 4, 17 tonight); round 3 had none in 82 with the older check. The 95 % interval for 1 in 100 is 0.03 to 5.4 %. `INFERENCE`: a clean tour has about 8 such releases, the 20 clean tours about 166. At 1 in 100 that would be one or two false stops, and **one is enough to fail the scored test** (chance of none: about 1 in 5; with the interval's ends 95 % and almost 0). So the "a little above 1 in 3" of D76 is too high for a start as it is. D76 had not counted this danger.

**What a repair could be** (`PROPOSAL`, nothing changed): let the check look longer, only while arm B's fingers stand at a cube's width. The price: a real drop with the fingers at a cube's width would be noticed later. That has to be tested against the recorded and new early drops first. It changes the robot's program: by P-210 (2) a new practice round and a new freeze.

**Also seen.** The two judges name different points for this tour (the second one adds 5.5 S2); both fail it. Tour 28143 (TF5): the watch stopped the robot, the check alone let the drop pass; the cube still touched a finger at the end, so the exception of P-295 applied, which was made after a result had been seen. Its time from the last touch can therefore not be given; my alarm of 0.15 s (D76) says nothing here.

Files: `releases.py`, `releases_2027-01-02.txt`. Records: `../E9_scored_g4/fault_smoke_d3/run`, reading: `../D36_pilot_report/results/d3_fault_smoke_reading.json`.
