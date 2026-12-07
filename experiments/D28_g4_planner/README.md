# D28 — G4 sequence planner: offline feasibility (P-178 step 2; UNSCORED; static kinematics only)

Planner over D22's checked grasp graph (`planner.py`; method in its docstring): a move X^q is a zero-cost step from
any state where face X is turnable (and, for q = 2, its half turn passed D22's check); handoffs and reorients cost
(handoffs, reorients) lexicographically. Static feasibility only (D22: end poses, approaches and sweeps
collision-checked; reorient paths between end poses not checked; no dynamics).

Run: `run_feasibility.sh` (WSL, detached), `planner.py --n 1000 --lengths 6,8,10 --seed0 178000`; 3.0 h single
thread. Sequences: `cube_logic.scramble.random_scramble(L, 178000 + j)`, j < 1000 (offline planning draws only; not
simulation seeds). Output `results/feasibility.json`, log `logs/feasibility.log`.

## Sanity (`FACT`)
The planner reproduces D22's FIXED-coax tour for "U L R D B F": cost (10 handoffs, 1 reorient), all of its edges
among the 12 D26 has run. With all grasp families the cost is the same but the plan uses 11 other edges.

## Results (`FACT`; 1,000 sequences per row)

| Families, length | Plannable | Handoffs mean / max | Handoffs per move | Reorients mean / max | Est. sim wall, mean / max (`INFERENCE`) | Sequences needing unrun edges | Distinct unrun edges |
|---|---|---|---|---|---|---|---|
| coax, 6 | 1000 | 11.65 / 12 | 1.94 | 2.06 / 3 | 133 / 141 min | 1000 | 90 |
| coax, 8 | 1000 | 15.65 / 16 | 1.96 | 2.69 / 4 | 177 / 188 min | 1000 | 90 |
| coax, 10 | 1000 | 19.65 / 20 | 1.97 | 3.34 / 5 | 222 / 235 min | 1000 | 90 |
| all, 6 | 1000 | 11.65 / 12 | 1.94 | 1.25 / 2 | 128 / 134 min | 1000 | 130 |
| all, 8 | 1000 | 15.65 / 16 | 1.96 | 1.60 / 3 | 170 / 181 min | 1000 | 131 |
| all, 10 | 1000 | 19.65 / 20 | 1.97 | 1.95 / 4 | 213 / 228 min | 1000 | 131 |

- Coverage 100% at every length, both family sets.
- Handoffs = 2 per move, less 2 when the first move is on U (the face turnable at the start). Cause (`FACT`, D22
  `graph.build`, FIXED): only arm A holds for a turn (32 turn grasps, all A) and only B turns; presenting another
  face needs A -> B -> A. Reorients rarely replace a handoff pair. More grasp families lower reorients, not handoffs.
- Unrun-edge uses (coax, L = 6): handoff 5,140; reorient 1,982; turn at a run pose with a new sweep (q = 2 or 3)
  2,049; turn at a new pose 589. Most used: B -> A at `COAX-p97:n-x:y+y` (1,474), A `n-y:y+z` -> B (932), then
  U'/U2-type sweeps at the ±y turn poses (460–558 each). Full top-15 lists in the JSON.
- Wall-time model (`INFERENCE`, from turn_dev4/tour_dev6 wall times on this host, two tours in parallel): 375 s per
  handoff or reorient, 470 s per turn.

## Limits
- Static reach and collision only; every new edge needs a planned transit and a dynamic check before it is executable
  (D26's tour plans each one offline).
- Random sequences are uniform over `random_scramble` (no immediate same-face repeats); not solves.
- Wall times are a linear model, not measurements.
