# Review of the R5 protocol and programs (`STEP23_R5_PROTOCOL.md`, `45fb3d4f`), 2026-12-24

DEVELOPMENT; UNSCORED. Second reader, **reading only: no program was run, not even a test.** The user has been asked and has not answered; this review claims no answer. **This is not the word that the gate asks for** (that goes into `docs/REVIEW_R5_PREPARATION.md`, later).

**Verdict: NOT READY. Two errors stop the programs, two rules have gaps. All are small.** The plan itself is sound and honest.

## 1. Outcomes

Good: every pair of verdict and score has one name, "accepted and bad" is called FAIL, SERIOUS and stops everything that needs a calibration, any refusal is a FAIL, there is no second set, and after a FAIL no further try with the same idea. Gaps:

- **A (MEDIUM). What follows NO READING is not said.** If pictures are not valid or a program stops: may R5 be repaired and rendered again, how often, with which list? `PROPOSAL`: "Only while no verdict exists and nobody has seen a picture or label of R5: repair, a new word of the second reader, the **same** list. Once. Otherwise R5 ends without a reading, and another list is a new test with its own page."
- **LOW.** Refused, but the scoring never ends: row 5 says FAIL, row 7 can be read as NO READING. `PROPOSAL`: "A refusal is a FAIL, whether or not the scoring ends."
- **LOW.** "Lines of d5's counted test": the outline is measured differently. Counted was the whole shift, here only the part across the outline (scoring of R1). That is a little milder. Say so.

## 2. What does R5 test at all?

- **The claim is right.** The first 8 poses are solved again in a fresh program in the same order, with the same light and the same renderer. The pictures should be the same bit for bit, and only the sensor noise is new. R5 cannot show that d5 sees a moving camera.
- `PROPOSAL`: do not only assume it. The render logs hold a checksum for every picture. The scoring can compare the first 32 of part 0 with those of part 2 and report the result.

| R5 tests | R5 does not test |
|---|---|
| does d5 accept a good setup on real edges that nobody has seen | does d5 refuse a bad one |
| is the cube then in the right place, on a new list of poses | moving cameras, wrong arms, slip |
| the whole way from picture to verdict, and its time | other camera placements, other light, a rate |

- **Is it worth a run? Yes, but for little.** It costs about 15 minutes, R1's pictures are spent, and S8a needs the time of one rig. But the answer is nearly known: d5 would accept R1, and the author expects 9 in 10. **A pass is a confirmation, not a strong test.** Only a FAIL would teach much.
- **What a pass may claim:** "Once, in simulation, for the camera placement of R1 and a pose list checked beforehand, checker d5 accepted a calibration from rendered pictures, and it placed the cube correctly to within 0.35 mm. No bad setup was shown to it. R1 before it was not passed."
- `PROPOSAL`, optional, needs the user's yes for 32 more pictures (about half a minute): after score and outcome, the first 8 poses once more **with one camera moved by 1.2 mm**. d5 has to refuse. That would be the only look at a bad setup on real pictures. It changes nothing in R5's outcome and is written down beforehand.
- The user should be told: "This test shows d5 one good setup. It cannot show that d5 refuses a bad one."

## 3. The checker, the seeds, R1's pictures

- **d5 is unchanged** (`FACT`): the checker, finder, fit, noise model and `src` are those of `585c3edc`. The gate compares them. Missing from its list: `step17_estimate.py` (sizes and colours of the cube) and `step20_pictures.py` (loads the pictures and adds the noise; it was changed for R5 in one harmless place). `PROPOSAL`: add the first; for the second see B.
- **Seeds are new** as pose seeds, and the stream is R5's own.
- **R1's pictures are used only in the rehearsal,** and no verdict is printed. **But it is kept:** the folder of the rehearsal still holds verdict file and report afterwards. The page says "neither shown nor kept". The score step must delete the folder `real`.

## 4. From the last picture to the verdict

- Loading, noise, fit, d5 and scoring read only files. In the rehearsal they get R1's real pictures in full size. That closes the gap of the straight-cube test. The poses shown again (`again`) meet real pictures there for the first time.
- **Seen only by stand-ins:** the new branch of the render script for R5 (own list, one grasp for all parts). The trial does not go through it, because it renders the state of R1. An error there shows at the first pose of part 0 and costs only minutes.
- The render script writes the inputs file last: right.

## 5. Errors found by reading

1. **HIGH. `step23_poses.py`, line 46: `q, _ = A.solve(...)`.** `A.solve` returns the pair (joint angles, gaps), not the joint angles. The program will stop at the first reached pose. Step 21 takes `sol[0]`. No test covers it, because the tests make the list up. `PROPOSAL`: also a test that runs `reached()` for one real draw.
2. **HIGH. `step23_trial.py`, lines 30 to 35: the way for different pictures cannot work.** The files are copied under the names of the old trial, but inside they still say `"run": "T5"`. The loader compares this with "T" and stops. So just the case for which the second rule is meant would end as a program error, **after** the pictures exist. The copy must carry `"run": "T"`, and a test must take this way to its end.
3. **B (MEDIUM). The reader's word is checked only before rendering** (`step23_gate.py`, line 99). For `trial`, `verdict` and `score` the gate asks only for committed files. So `step23_verdict.py`, `step23_score.py` or `step20_pictures.py` could be changed after the pictures exist, and the gate would say GO. The page promises "after that commit no program and no list may change". The check belongs before **every** step.
4. **LOW.** The rehearsal writes down the commit but not whether the files were committed. It should refuse uncommitted code.
5. **LOW.** The verdict file always says that the repeated poses "had nothing to find". That should follow from the comparison in section 2.

I found no other error in verdict, scoring, gate and launcher. The file guard does not block any file that the verdict needs.

## 6. Before the author runs tests and rehearsal

1. Repair errors 1 and 2, each with a test that takes this way.
2. The reader's word before every step (B); add `step17_estimate.py` to the compared files.
3. Page: what follows NO READING (A), refusal without a score, the outline line, what a pass may claim.
4. Rehearsal: refuse uncommitted code, delete the folder at the end.
5. Compare the pictures of the repeated poses by their checksums and report it.
6. Decide whether the moved camera (section 2) is offered to the user.

Then list, tests and rehearsal, and only then my look at the code for the gate. Nothing before the aiming run has ended.

## A correction to my own review of d5's counted test

I wrote that undisturbed rigs reach -0.48 % in the size of the cube. That value belongs to the one undisturbed rig that came out bad. The 59 good ones reach -0.31 %. The author is right, and there is more room (limit 0.5) than I said.

## Not checked

Everything that needs a program: tests, times, memory, whether the list is found with the first seed.
