# Second reading: the pausing tour and the robot that aims (2026-12-31)

Read: branch `g5-pausing-aim`, `82e55abb`, folder `experiments/D63_pausing_tour/`, against `main` at `e57a12c5`. No simulation, no MuJoCo, no planner. Short names: **SRC** = `pausing_source.py`, **PAU** = `pause.py`, **PT** = `proof_tour.py`, **ST** = G4's `seq_tour.py` (`65a46f0d`, the same blob on `main` and on the branch). RAN = I calculated it with a program of my own.

## Verdict

**The ninth replacement is right, and without a pause it is today's tour.** I found no way in which a pause changes time, drop check, watch, finger check or angles of receives already flown. It is off. **It is not ready for G5 tours** (M1 to M4). **The proof tour may be asked for;** nothing below has to be repaired before it, but section 4 names what should be run first.

## 1. Your questions

| Question | Answer | How |
|---|---|---|
| Same angles and movements without a pause? | **Yes, as far as it can be seen without a simulator.** Only the function `run` differs from G4's text, and in it only `carry`, besides six new inner functions; taking the edits back gives G4's text. Angles: I compared the robot's rule with the **judge's own reckoning** (`aim_check.py`, another program): equal for all 10 plans of round 4, all 30 scored plans, and 282 rows glued from two plans. G4's text and the pausing text gave the same commands bit for bit on the toy for three **scored** plans, which the author had not used (33000 to 33002) | RAN |
| Several pauses in one tour, also right after a carry and right after a receive? | same commands and record for two of these plans (5 pauses each). The third was refused, see L1 | RAN |
| Really off? | yes. `ENABLED = False` (SRC:33); `load` refuses every real handoff (SRC:172). The only other door is the mark `TOY`, which no real module has. Nothing outside D63 loads it | READ |
| Time, drop check, watch, finger check | unchanged. No step is made in a pause. Drop check and watch live inside one hand-over and are closed before the next operation begins (ST `b_receive`, `a7d_finish`, `watch_finish`), so none is open at a pause. The carry's loss rule is closed before the question is asked; if it has fired, the carry returns before the pause is reached | READ |
| Safe stop in a pause | state KNOWN, reason of the pause, one second of standing, whole record. After a carry arm B first comes down as always (C3), then the tour stops: a movement **after** the refusal, but the usual one | RAN on the toy, READ |
| Pause right after a hand-over | to arm B: refused (`NOT_HERE`). To arm A: allowed; if a half turn follows, refused with its reason | READ; RAN on the toy |
| Frozen or controller files | **none changed** against the branch's base `40235ea2`. Nothing of the list in `tools/post_pilot_check.py` is in the difference. `aim.py`, its numbers and `turn_log.py` on today's `main` are the pinned ones | RAN (git) |

## 2. Findings

**M1 (medium). A carry of a kind that the angle table does not know counts as zero, and nobody is told.** `aim.py`, `angles`: `added_by_a_carry.get(..., [0, 0, 0])`, the same for pairs. The table knows **two** kinds of carry. RAN: 11 of 47 carries of round 4 and 41 of 153 in the scored plans are of three other kinds; unknown pairs: none. That is G4's registered rule and no fault of D63. But after a pause a plan can come in that nobody has looked at, and the record gives no sign. `PROPOSAL`: the pause writes the unknown pairs and carries into its entry; `aim.py` stays as it is.

**M2 (medium). No judge checks the angles of a paused tour.** G4's judge works them out from the plan **file** (`verdict.py:157`). In a paused tour this file holds only the first part, so `plan`, `plan_meta`, `moves` and `plan_sha256` of the record name that part, and G4's judge would fail a good tour. G5's judges (D59) do not look at `aim` at all. `aim_check.expected` gives the right angles if it gets the whole list without pauses; that list can be built from `pauses[].plan`.

**M3 (medium). The refused case is not rare enough to wait.** AIMING page, section 3: "one of ten plans begins with a turn, so it is probably rare". RAN over 40 plans: 7 begin with a turn, **3 with a half turn** (all in the scored list). If G5's hidden part ends with a receive of arm A, about 1 tour in 13 would end in this safe stop and count as not completed (`INFERENCE`). One of the three ways out has to be chosen before S7.

**M4 (medium). A disturbed tour loses its record under G4's runner.** `NotStill` carries the record (PAU:312-316). PT writes it; `run.py` would turn the error into an `exception_record` and drop it. G5's runner has to save it.

**L1 (low). The 5 mm check on entry.** PAU:39 and 185-196 were set before the robot aimed. On the toy it refused a good plan (5.2 mm, the toy's own doing). RAN on the real records of rounds 3 and 4, hand against planned grasp at all 119 places where such a pause is possible: at most **2.9 mm**; s28176: 2.1. After an aimed receive up to 3.8 mm, but there no pause is possible. So it holds, with 2 mm to spare.

**L2 (low). The user's yes names only the hash of the tour's text** (PT:57-72). `pause.py` and `proof_tour.py` may change afterwards without the row noticing. Name the commit too.

**L3 (low). Angles after the pause depend on the hidden turns,** because the rule follows the whole row. That is the arm's own history and no help for reading or planning, but v3 section 7.1 forbids the hidden turns to everything above the executor. One sentence should say that the executor uses them for the angle.

**L4 (low).** A refused plan can leave `B_start_posture_minus_plan_rad` in the record (the check writes before the angles are compared).

## 3. What the proof tour cannot show

1. Another rest than the planned one: it gives back the stored operations, so the new angles are the old ones by construction.
2. The strict form: ticket, reading, solver, bookkeeping of the grasps. It is switched off there.
3. The real work of a pause: pictures, reader, compiler in other processes, with their memory and time.
4. A refusal, a time limit or a disturbed pause on the real arms.
5. A pause between an aimed receive and its half turn; kinds of carry that s28176 does not have.
6. Free room for the turned hand in a plan that comes out of a pause. Nobody measures it yet (the author says so).
7. The commands themselves are not stored in round 4; only trace, signals and record are compared. One tour, no rate.

## 4. Before the proof flight

1. All tests of D63 in one clean state, above all `test_d63_pausing.py` and `test_d63_proof_tour.py`. I ran them and `test_d63_aim.py`: 148 passed, none failed.
2. One toy test with **several** pauses in one stored plan; the author's have one, or one before every operation.
3. The files that git does not hold have to be in the checkout (the card says so), then the start test.
4. Not beside the scored run, D-3 or any other simulation of ours. After G4's freeze the pins are compared again.
5. The user's own yes for this version. None exists; I claim none.

## 5. Not checked

The toy has no physics: nothing here shows that real steps are the same. `compile_ends.py`, `return_home.py` and the tests that use the planner were not read or run. The hours table was not recalculated. Of round 4 I read angles and, after P-308, the places of arm A's hand.
