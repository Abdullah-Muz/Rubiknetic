# G6: run B and the two long plans, independent look before the user is asked

2026-12-26. Read: `g6-offline-tools` at `f29108c0`, folder `experiments/D49_g6_offline`. Nothing real was run: no MuJoCo, planner, compiler or simulation, only stand-ins. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
Own tests: `docs/review_g6_run_b_and_long_plans_2026-12-26/test_run_b_and_long_plans.py` (21 cases, all pass; those called "finding" pass as long as the weakness is there).

## 1. Verdict

| | Verdict |
|---|---|
| **A. Run B** | **READY after two small things:** repair one failing test, and correct one sentence on the card (A1, A2) |
| **B. Long plans** | **CHANGES NEEDED FIRST.** As it stands it would refuse to begin (B1). Three weaknesses could cost hours or a try (B2 to B4) |

## 2. Run B

**The repair is right.** A finished plan is written at once and again later, the comparison is made from memory, and a cut-off run is compared without a new compile. A try that ended at its own limit is never repeated.

**A1. One of the author's own tests fails at `f29108c0`** (`FACT`): `test_d49_compile_one.py`, `test_the_switch_is_on_in_the_start_file_only`. It allows one program to use the start file that turns the compiler on; the new `g6_compile_long_inside.py` is a second one. Harmless, but this test guards the switch and must not stay red. The list should name both files.

**A2. "All 12 new kinds" is not quite right.** My own count over the ten stored plans:

| Plans | Left out of what run A lacked | Round 3 time |
|---|---|---|
| `528163` + `528170` (proposed) | **one planner edge:** the clockwise quarter turn at the side -y | 37 minutes |
| **`528163` + `528165`** | **nothing** | 42 minutes |

- `FACT`: 528163 and 528170 do cover the way after a dead end, a later choice (carry and receive) and turns at +y and -y.
- `INFERENCE`: the missing kind uses no other line of the compiler. `turn_sweep` asks only whether the turn is a half turn, and -y counter-clockwise is there.
- `PROPOSAL`: take `528165` in place of `528170`: five minutes more, and the sentence is true. Or keep the pair and change the sentence. Both are fine.

**Small things, none blocks:**
- **A3.** "May begin again, three times at most" means three tries in all, so two repeats (`tried_before`). The row should say "at most three tries in all".
- **A4.** A kept plan is not written in one move. If the computer goes off in that moment, half a file stays. Then a new compile is refused and `--kept` ends with a Python error. Write to a second name and rename.
- **A5.** `compare_kept` does not compare the kept file with a checksum recorded earlier, and says nothing if its own result cannot be written.

## 3. Long plans

### To repair before the user is asked

**B1. It would refuse to begin today** (`FACT`). It wants D64's files exactly as in `96820eb2`, but reads them from a working folder that moved on to `f6f64606` this morning (`gap_measure.py` changed). The author's own test fails for this reason. Pin the new version and read it from a checkout that nobody works in.

**B2. A finished long plan can be lost, the fault that was just repaired for run B.**
- If the window closes, or a check of ours fails, in the seconds after the compile, the plan is kept. But there is no way to judge it again, and a new try is refused.
- After a hard end at that moment it is compiled again, although it lies there.
- The checks have never seen a plan of 95 operations, so an error there is quite possible. It would cost the try of a compile of one hour or more. A way like `--kept` is needed.

**B3. The order puts the untried part in the middle.** After the first compile come the two gap programs, which have never run in this program. Any trouble there (refused, error, GAPS BAD) ends the sequence, and the second plan is not compiled. `PROPOSAL`: both compiles first, then both gap steps, then the one outside.

**B4. Four hours may be too short for the answer "limit".**
- `FACT`: per tried step round 3 needed 32 to 54 s, not always the 35 s of run A's plan. In the guard's pace (0.70) the slowest needs 38 s.
- 400 steps then take 2.5 to 4.2 hours, and up to 6 at round 3's pace. The result would be NOT FINISHED, which stops the sequence and may not be repeated.
- `PROPOSAL`: six and a half hours. The expected time stays 40 to 95 minutes.

### Can NO PLAN and an error of ours be confused?

| Case | Result now | Right? |
|---|---|---|
| Compiler breaks, wrong input, other steps planned | PROGRAM ERROR | yes |
| 400 used up, jump, no way | NO PLAN with its reason | yes |
| **B5. Static check refuses a plan that the compiler calls complete** | NO PLAN | **No.** Even a wrong setting of ours (stand limit missing) reads "NO PLAN". Two programs contradict each other then: a result of its own, cause first. Run A calls the same case PROGRAM ERROR |
| **B6. The ordinary process outside crashes** (memory fault, abort) | NOT FINISHED, "ended from outside", may be repeated | **No.** Only signals that somebody sends (TERM, HUP, INT, KILL) are "from outside" |
| **B7. D64's part is too slow or crashes** | the whole gap step is lost, with our own finished result | **No.** The page says it reports and does not decide |

### Are the outcomes fixed well enough?

"Good" without a stored plan is fixed well: planner agrees, compiler complete, static check, whole and genuine, gaps, and the same plan outside. **The table "Both plans together" has gaps (B8):** time used up, gaps bad after a good compile, static check, and two different reasons. Each needs a line before the run.
Since P-265 D64 is read independently; the page still says it is not.

### Outside, left behind, draws, aiming

- **The way outside uses round 3's settings** (`FACT`, by reading): `_init(8, [5, 6, 8])`, tag `k8-x568-sg10`, the same line-by-line copy of round 3's compile. Only the place of the robot model differs, as in the list of the guard. The two small programs in the file have never run with the real parts.
- **Nothing is left behind** when a limit, the window or the caller ends it (tried). A process that the ordinary one starts itself would survive; the only ones are short calls of git, so this does not matter.
- **The two draws are free** (`FACT`). The register lists 880000 to 880999 as "used, tests and probes". In documents, programs and lists of all branches on the server the two numbers stand only in D49 and in one test of D53. No list of trials names them.
- **They are also the two long plans of S1,** where "all must compile". If one fails here, S1's rule is already broken. The page should say so.
- **Aiming at `73c70220` changes no planner, compiler or robot file: right** (`FACT`). Of the 49 listed files 46 are the same. The other three belong to G6 and do not exist there in this form. The shapes of the robot are not in git, so git cannot speak for them; the program compares their checksums at the start.

## 4. Before G4's freeze?

**I agree with the order, but not fully with the reason.**
- `FACT`: `compile.py` stands in G4's `FROZEN_PATHS`, and both limits lie in it.
- **But G6 is not bound to G4's file.** The limit of 400 is one number that G6 can set higher in its own process, with the file unchanged; a plan that needs fewer steps stays the same. G4's own text already speaks of a value "for a G6 compiler only". The jump is harder: it is looked at only at the end, so G6 would need a search of its own. That too can stand beside the frozen file.
- **And the freeze is not the first date.** `compile.py` must also stay as it was in the practice round that counts. If G4 is to be changed for this, it has to be before the next practice round.
- `INFERENCE`: 400 will hardly be reached. In all short plans 45 was the most, about 1.0 to 1.5 for each operation. A jump or a step without a way is more likely.
- **So:** run it soon, because it is cheap and answers G6's largest question. **G4 should not wait for it,** and a bad answer does not mean that G4's file must be changed.

## 5. What could waste a try

1. Another run beginning beside it. The program looks only at its start, and between two aiming tours it may see nothing. **Begin only when the aiming window is closed for good.**
2. Work in `Rubiknetic_wt_g6_offline_tools` or in D64's folder meanwhile. Every later step wants a clean commit that is on the server. That costs a night, not a try.
3. Closing the window, sleep, mains power, an update of Windows.
4. For B: a first run of the gap programs with the real parts, unless B2 and B3 are repaired.

## 6. What the question to the user must contain

**Run B**
- Two stored practice plans are compiled again in the closed-off process and compared to the last digit; nothing moves, nothing counts.
- 26 to 42 minutes, two hours at most; about 0.5 GB; own window; not beside the aiming runs.
- It ends at the first difference. A cut-off try may begin again, three tries in all.
- It shows more ways of the program, not long plans.

**Long plans**
- Question: can the program make a plan for a whole cube at all? Nobody knows. Two made-up cubes, 19 and 20 turns; no simulation, nothing counts.
- 2 to 5 hours, **with the longest time named** (by the limits about 13 hours now, about 21 with mine; the page says 9), over several evenings; under 1.5 GB; own window; after the aiming runs.
- One try for each step, three after a cut from outside. If one fails, no other cube is taken in its place.
- What a "no" means: G6 needs a change of its own; G4 is not touched. Two of two is little proof.
- The names 880021 and 880020 and the words "may begin again after a stop" must stand in the row.

One question for each. If only one is asked, the long plans tell more.

## 7. What I ran, and what not

- **Own tests:** 21 passed. **Author's tests:** run B 13 passed; long plans 34 passed, 1 failed (B1); `test_d49_compile_one.py`: the first 28 passed and 1 failed (A1), of the later ones I chose 14 cases, all passed (some of them the same as before). One command was cut at its time limit and split.
- **Not checked:** the real compiler, both gap programs and a real window with these programs; `g6_camera_end.py` and the page on the first solve; whether the long plans compile.
- **Slip of mine:** again a bare `python3 -` at the end of a command, against the rules. It did nothing, was stopped, and none was left running.
