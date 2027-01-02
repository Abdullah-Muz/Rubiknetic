# D81: how the new deliberate drops are read (written before anything is flown)

2027-01-02. DEVELOPMENT; UNSCORED. Approved by the user: P-319. Programs: `drops.py` (flies), `read_drops.py` (reads). **No change of a rule after the first flight of the series** (the trial X0 is a trial of the program only; its values are not looked at beyond "did it run and save").

## The question

The repair lets the drop check look until 1.2 s instead of 0.6 s after arm A's fingers part, but only while arm B's fingers stand between 54.68 and 56.18 mm. **Can a cube really be lost while they stand there, and would the longer look then call it held?** In every recorded real drop arm B was open; those say nothing about it.

`INFERENCE`, before the run: a cube is 57 mm wide, so fingers at 56.18 mm or less still press it. A real loss should need wider fingers, and there nothing changes. The series tries to break this: fingers commanded to 56.0, 56.5, 57.0 and 57.5 mm, force settings of 10, 5, 2 and 0 N instead of 40, and grips of only 3 and 2 mm depth.

## What is flown

Seven flights (S1 to S3 single handovers, T1 to T4 tours, seeds of the development pools), each with a clean line and eight copies from the first step of the release on: 63 releases. The weakness is a command to B's gripper; nothing is written to the cube.

## What counts as lost

D45's labels from fingertip forces and the cube's place, never from the wrist force, a width or a decision: **lost** = "dropped" or "partial_load" (for at least 0.1 s no gripper holds the cube) at any time up to the end of the recording. "slip_in_B" (held, but moved by more than 1 mm or 2 degrees) is reported by itself and is not a loss. "unclassified" is reported by itself; if the longer look says "held" there and today's rule "drop", it counts as harm.

Both rules are replayed on the same recorded signals (`replay.py`): today's (0.6 s) and the new one (1.2 s). In the tours the robot's own decision must equal the replay of the new rule; otherwise it is a program error and nothing is read.

## The word, first line that fits

| | Word | When |
|---|---|---|
| 1 | **PROGRAM ERROR** | a flight or copy is missing or broke, or the robot's own decision differs from the replay |
| 2 | **HARM** | at least one lost (or unclassified) cube that today's rule stops and the longer look calls held |
| 3 | **SAYS NOTHING** | fewer than five lost cubes that today's rule stops |
| 4 | **STOPS THE SAME DROPS** | everything else: every lost cube that today's rule stops is stopped by the longer look, too |

**HARM means the repair is not used in this form.** STOPS THE SAME DROPS does not show a rate; with n such drops and no miss, a miss rate up to 1 - 0.05^(1/n) stays possible (five: 45 %, 20: 14 %).

## Reported beside the word, without a rule

- At how many lost cubes B's fingers stood in the band at a look at or after 0.6 s. **If at none, the new rule was never asked there, and the word rests on the rules being the same outside the band;** then this is said in the same sentence as the word.
- Lost cubes that both rules call held (the check never sees them; D45 knew that for an open arm B), and the time of the loss.
- Held cubes that either rule stops.
- B's real width at every look, and how far the cube moved in B's hand.
