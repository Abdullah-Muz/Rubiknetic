# D47 step 22, stage 2: checker d5 on 320 counted synthetic rigs. All pass lines met

**DEVELOPMENT; UNSCORED; SYNTHETIC distances with errors like R1's, no picture, no render. 2026-12-24.** Rules: `STEP22_D5_PROTOCOL.md` version 2 with section 5.1. Data: `results_step22_count.json`, code and settings
`585c3edc`, pushed before the first counted rig. d5 was made after R1 and after the blindness test had been seen. **It would accept R1; that is no evidence, and R1 stays failed.**

## 1. The lines

| | Line | Result | Limit that follows (95 %, one-sided) |
|---|---|---|---|
| near rigs of the counted kinds (1 to 2 times a line) | at least 59, at most 1 accepted | **65, 0 accepted** | wrong acceptance at most 4.5 % |
| near rigs of group camera A (sudden, slow, late) | at least 30, at most 1 | **31, 0** | 9.2 % |
| counted rigs above 1.5 times a line | 0 accepted | **0 of 56** | 5.2 % |
| undisturbed good rigs | at most 3 refused | **2 of 59** | wrong refusal at most 10.3 % |

The stop rule was never met. No round had to be added after the 20th. 60 undisturbed rigs were run; one of them (4022) came out truly bad (1.36) without any disturbance and was refused. So 3 of 60 undisturbed rigs gave no calibration.

## 2. By kind (20 rigs each)

| Kind | Good: accepted | Near: accepted | Above 1.5: accepted | No fit |
|---|---|---|---|---|
| slip | 9: 0 | 5: 0 | 8: 0 | |
| wrong gripper poses | 12: 0 | 2: 0 | 6: 0 | |
| narrow | 12: 0 | 2: 0 | 1: 0 | 5 |
| drift | 7: 0 | 10: 0 | 5: 0 | |
| camera sudden | 11: 1 | 5: 0 | 5: 0 | |
| camera slow | 2: 0 | 15: 0 | 10: 0 | |
| camera late | 5: 0 | 11: 0 | 7: 0 | |
| camera turns | 11: 1 | 7: 0 | 5: 0 | |
| two cameras together | 14: 1 | 4: 0 | 4: 0 | |
| two small disturbances | 15: 0 | 4: 0 | 5: 0 | |

"Near" and "above 1.5" overlap between 1.5 and 2. **By kind the numbers are small:** 0 of 5 allows up to 45 %. "Narrow" has just the 3 bad rigs that the protocol asks for.

- **The repeated poses carry the late movement alone:** 17 of the 97 bad rigs were refused by one test only, all 17 by the first poses shown again (13 of them late movements). Without these 32 pictures d5 would be blind there.
- **d5 is strict with disturbed rigs:** 95 of 98 disturbed rigs that were still good were refused. d3 accepted no rig at all, good or bad, so with 80 poses it is no use as a comparison.
- Undisturbed good rigs: cube right to 0.03 to 0.10 mm (line 0.35); two s.d. at the cube 0.06 to 0.11 mm (limit 0.15); quarters at most 0.10 px (0.20); poses again 0.12 to 0.59 px (0.55, **little room**: one good rig refused, the other for a step of 0.12 mm).

## 3. The camera lines of the plan (second definition)

**10 of the 59 undisturbed good rigs miss the plan's camera lines** (largest place error 1.77 mm); of all 69 rigs that d5 accepted, 14 miss them. In all of them the cube is inside its line. This is the price of dropping the 1 mm line: about one accepted rig in five. **That needs the user's own word** (question in section 6 of the protocol; no answer exists).

## 4. Arms (outside the pass lines)

**Arms: not measured, exact in the simulation.** What wrong arms would do:

| Kind | Bad in the measure of arm A | d5 with the made-up plate accepts | without the plate |
|---|---|---|---|
| one common factor (0.1 to 0.5 %) | 15 of 20 | 0 | 13 of 20, **8 of them bad**, cube up to 2.9 mm off in the room |
| one link (0.2 to 1.0 mm) | 10 of 20 | 6, all good for arm A, up to 0.61 mm off in the room | 7, none bad |
| joint zero (0.03 to 0.15 degrees) | 11 of 20 | 3, all good | 3, none bad |

Single links and joint zeros stay a stated limit: many are caught by the single poses, but this was not a promise, and against another arm the six accepted links are off by more than the line.
> In simulation, with arms whose lengths and joint zeros are exact. The calibration would not notice wrong arm lengths. A real robot needs a measurement of its arms first; we named one and did not test it.

## 5. What this does not show

- Not that d5 works on pictures. Edges here are numbers. The edge finder's error that looks like a cube 0.25 % too small was put in, but its cause is unknown.
- One camera placement. The moved rigs of S8a are other placements.
- Not a camera that moves during or after the last pictures; not a camera that moves and comes back.
- "Bad" follows the lines of the protocol; the outline of the robot was judged with the whole shift of its points, a little too strictly.

## 6. All settings tried, and slips

- Tuning rigs: 148 (seeds 3001 to 3038), files `results_step22_tuning.json` (1: limit for the repeat 0.25 px, first sizes), `2` (0.45 px, second sizes), `3` (20 undisturbed), `4` (0.55 px and the rule for the pose list). Limits 0.20 px, 0.15 mm, 0.04 % and 0.10 mm never changed.
- **Added after the second reader's look and before the first counted rig:** a pose list has to show the cube to every camera (planned share at least 0.18; protocol section 5.1). Without it d3's old test would refuse about one good rig in ten.
- **Slip:** for about three minutes two counting processes ran at once, against the rule, because my waiting script misread an old line; I stopped the second. Both make the same rigs from the same seeds. 320 rows, none double; five rigs from that time made again are identical. Two or three short looks at the table ran beside the
  counting as well. Largest memory 167 MB per process.

## 7. Added after the second reader's check (`59e26862`), 2026-12-24

- **The size of the cube:** the -0.48 % (limit 0.5) that the reader names belongs to the one undisturbed rig that came out bad; the 59 good ones reach -0.31 %. Still: if the unknown error of the edge finder is a little larger on other pictures than in R1, d5 will refuse good rigs.
- **The rule for the pose list helped to meet the line for good rigs.** Without it about 6 of 60 would have been refused and d5 would probably have missed that line. The result holds only for lists checked in this way.
- The hours for S8a in the protocol count only pictures. With the fits it is about 15 to 19 hours.
- Protocol section 5.1 says 133 tuning rigs; 15 more came after that sentence and before the commit: 148.
- All 320 rigs were refused by d3, so "better than d3" cannot be said.
