# Review of page version 2 and the programs for aiming, trial and step 1 (P-243), 2026-12-24

DEVELOPMENT; UNSCORED. Second reader. Page `DESIGN_AIM_V2.md` (`e64d63f1`), programs `edc88419` (`g4-repair-design`), `RUN_CARD_AIM.md`. No simulation step, no start of the launcher.

**Verdict: READY FOR THE TRIAL. Reviewed checksum: `437f9f6e74e5d6f3`.** Step 1 may follow with the same checksum if the trial is complete and no hard stop is shown. After any change of a program my word is void.

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

## 1. Points A, B, C of the first review

All three are in the page, none weakened: both further conditions for "less twist" (section 6), the table before / in / after the turn and after the next handoff with the sentence, and what a success would cost, before the first run (section 3). Step 1 does not spoil the slope test: angles, turns and limits stay fixed, the twist stays sealed, and only "go on" or "stop" is left.

## 2. Is the turned hand the only difference?

**Yes** (`FACT`, line by line; the frozen file is the one on `main`). Nine lines are added, none changed:

| Lines | What they do |
|---|---|
| 1 | `AIM = None` |
| 2 | the target of A's hand in `R1`, turned about the place where the controller believes the cube's centre to be |
| 2 | branch point after `T1` |
| 2 | hands the lists over for saving |
| 2 | end after the next handoff |

- The planned grasp itself stays as it was: the estimate of the cube in the hand and the re-centring before the turn still use the planned direction. That is what turns the hand back.
- **The controller reads nothing forbidden.** `hand()` gets number, planned pose, believed centre and the angle of the table. The record and the true pose are used only for "equal or not" at the branch point, for saving and for reading. They can stop a run, not steer it.

## 3. The angle table

`FACT`: recomputed with my own program, hand directions from the plans, the 180-degree flip included. **All five angles agree to 0.0001 degrees, the rounding of the table.** The hand turns by **minus** the wanted change of the cube; that is right. The check by the rule itself, expected twist in degrees:

| | No angle | Table | Opposite sign |
|---|---|---|---|
| s28171 t2, s28164 t2 | 0.60 | 0.00 | 1.20 |
| s28164 t6 (limited to 1.0 degree) | 1.48 | 0.30 | 2.65 |
| s28163 t4 | 0.69 | 0.00 | 1.38 |
| s28163 t8 | 0.36 | 0.00 | 0.73 |

The fixed numbers come from eight tours of D10 and PR2; of round 3 only the plans are opened.

## 4. Branching and hard stops

- Before every branch: trace, sensor values and the cube's place equal to the record bit for bit, otherwise the end. Right.
- **The branch with angle zero is worth its 0.2 hours.** It is the only proof that forking, the inserted lines and the end of a branch change nothing.
- All hard stops of the page are there, "re-centring gave up" at every re-centring included. What the record itself already missed does not count.
- LOW: with two branches in one tour, the first one's hard stop is seen only after the second (at most 0.4 hours more).

## 5. The end of a branch: saving and reading

Read line by line. All names used there exist in the real objects. **One gap in the rehearsal, closed by me:** the author's tests put a plain list where the simulation has its own class for the trace (`TraceBlocks`), and plain numbers where it has NumPy types. I ran all three jobs from the branch to the report with the **real class** and NumPy numbers and arrays in phases, turns, handoffs and decisions: everything saved, read back, complete.
Own tests of the author, run by me: 28 and 27 passed. Dry run: READY, 503 program files and 51 inputs as in round 3.
**Not shown by any rehearsal:** memory at the end, a real fork of the simulation, the comparison at the end of the zero branch. The trial is there for these.

## 6. What the reader shows

- Only what section 4 of the page allows. The twist cannot be worked out from it. The logs hold names, times and codes; errors are printed as kind and place, without text. The tour program itself prints nothing on this way.
- **Hard stops in the trial by kind, without a value: agreed.** A dropped cube must not stay unsaid.

## 7. The launcher

- P-243 in the exact form, my checksum, one job at a time, 5000 MB, lock: right.
- Hours: failed and interrupted starts count, start refused if a job could end above 5.0 hours at 22 s per simulated second, running job ended at 5.0. My times for the jobs: 130, 286 and 323 simulated seconds (plan 132, 290, 326). Together 3.1 hours, slow 4.6. **On a slow machine there is no room for a repeated job.**
- Ctrl-C ends the replay too; the same command goes on; old files are renamed unread.
- The user's other project is neither counted nor touched. Another simulation of ours is refused.
- LOW: after a program error (code 5) nothing but the run card prevents the same command from starting again. Follow the card.
- LOW: while the computer sleeps, the hours go on. That errs on the safe side.

## 8. "Less than half of the angle: end"

Computed as the page says: cube in A's hand before the turn, branch against record, weighted by the angle over all four branches; both axes apart; "against the hand" in two of four. I worked it out by hand from the made-up files: 0.738 together, 0.50 and 0.85 per axis, the same.

## Small things, none before the trial

- The head of the page still says that the user has not answered and that it is not reviewed. P-243 and this review are newer.
- The trial branch s28171 t2 is one of the nine branches of step 2. Say before step 2 whether it is used or run again; it must stay sealed until then.
- The static gaps (smallest 12.0 mm) were not recalculated by me; I read the program and its result.
