# G4: the check that decides whether the cube was dropped (for the user)

**The open G4 questions are now put together on one page: [`G4_DECISIONS_AFTER_PR3.md`](G4_DECISIONS_AFTER_PR3.md). This page is an annex to it.** *(2026-12-24, 10:13Z: a short test is proposed first; whether this check is kept or changed is asked after it. The recommendation below was made before the risk from the twisting cube was described.)*

**`PROPOSAL`, 2026-12-24. Nothing is decided, no answer is recorded here, no code was changed.** You accepted PR3 as a passed practice round under exception V8 (P-223). The question of this page is still open; it comes after the choice between way I and way II.

## The problem

When arm A lets go, arm B's force sensor must feel the cube's weight; if not, the robot stops: "drop suspected". This can be wrong: sometimes A still touches the cube for a moment and carries part of the weight. One such false stop in a clean tour of the scored
run means **G4 not passed**.

- **Chance of at least one false stop in the 20 clean scored tours: about 23 %, range 0 to 53 %.** It rests on 15 recorded tours (PR2 and PR3, one-layer receives; put together only for this estimate, not to judge PR3), none of which had a false stop. One single release makes most of it; without that release it would be 4 %. The range is too
  narrow: it cannot contain a release worse than those seen. A second calculation with separate code gave the same numbers.
- Other failures come on top: 10 good tours out of 10 do not exclude a failure rate of up to 26 % per tour.
- **The check can also miss a real drop: one of the six recorded ones** (28143, the cube came to rest on B's open finger). A second watch, added because of that case, stopped the repeated tour 2.4 seconds later. No choice below repairs the check itself.

## The choices

| | **A. Keep the rule** | **B. Change the rule** | **C. Allow a stated number of safe stops** |
|---|---|---|---|
| What happens | A false stop fails G4 | The check becomes more patient. New practice round, ten tours on new seeds; PR3 no longer counts | Robot unchanged. Fixed before the freeze: for example, one of the 20 tours may end with this stop if the records show that B held the cube |
| Cost | None now. If it goes wrong: 55 to 57 hours of tours, then a new revision, review, freeze and seeds | About one day of machine time (PR3: 23.4 h), plus code, tests, reviews. The round can fail too | Scoring files, tests, reviews, plan text. No new round |
| Rules you must lift | None | **"No fourth round"** (P-209, P-210 (2)), P-212 (5), P-198; also "no re-tuning" (P-201 (2)) if D45's results are used for it | "A safe stop in a clean tour fails it" (P-183 D4) |
| Failing through false stops | about 23 % (0 to 53 %) | small on paper, not shown on new tours | with one allowed: about 3 % (up to 17 %) |
| The claim | Unchanged: "20 of 20 clean tours" | "20 of 20", with a robot program changed after three practice rounds | Weaker: "at least 19 of 20, one false alarm allowed" |
| **Strongest objection** | "You knew your alarm could wrongly end one run in four, and you started anyway. If it happens, you will ask for another try." | "You changed the alarm until it no longer disturbed you, and drove a fourth round after promising there would be none." | "You lowered the pass mark after seeing that your own check might fail it." |

**B and C are loosenings made after PR3;** every report must then say so, with reason and date. **Whatever you choose,** every report must also say that the check missed one of six real drops.

## My recommendation

1. **Keep the rule for now; decide after the test "D45 stage 0" and before the freeze.** In D45 the robot drops the cube on purpose: 20 trials, 6 to 14 hours, already approved (P-201 (2)).
2. **Run D45 before the fault tours "D-3", and decide between the two.** Both come before the freeze anyway. If the rule changed after D-3, D-3 would have to be repeated.
3. **Write down before D45 starts what each result will mean** for A, B and C.

**D45 cannot measure false stops; the 23 % will not become more certain.** It can show how often a real drop is missed because the cube rests on B's finger, and whether a more patient check would see real drops too late. If your choice does not depend on that, you can decide now.

---

## Annex 1. Does "D45 first" work?

**Yes, technically.** `FACT`: on the files as they will be after merge 2, all 20 trials and the first comparison run pass the dry check that the launcher makes, and D45's own tests pass (125 passed, 2 skipped for lack of git). The launcher does not ask for D-3 and needs only
`g4-d45-inject` on `main`. `post_pr3.sh` refuses nothing in that order. **Not shown:** no simulation was run; D45's first step, the exact comparison with an old tour, is still to come.

**Rows to change:** P-201 (3), P-210 (3) and P-212 (6), only in the words "D-3 before D45". P-188 D-3 a (D-3 at the code to be frozen) and P-198 (D45 before the freeze) fit as they are.

**Missing** (nothing was changed):
- the row for the order. The page that says beforehand what each result means now exists (`STAGE0_READINGS_BEFORE_RUN.md` on `g4-d45-readings`; its closing check says ready, `6ce78122`);
- ~~a small program that applies the other forms of the check to D45's records~~ (done: `score_options.py`, same branch);
- your answer A2 with the launcher patch LS2, if your other project runs at the same time;
- a list of the D45 files to commit, because git ignores its output folders;
- the order in the runbook (P5 to P7), in `post_pr3.sh` with its tests, and in the pages of D45 and D-3. **Until then a trap:** after its D45 step `post_pr3.sh` names the video and the freeze as next. It does not remind you of D-3, and nothing checks that D-3 was run.

**One correction to the reason:** D45 is not the only new evidence on drops; D-3 has one drop tour too. An older design page (`experiments/D51_pr2_rca/OPTION_DESIGNS.md`) wants D45 on the new code after a change. For a rule that only decides later whether to stop, the same D45 records can be judged again offline (`INFERENCE`, D45 `DESIGN.md` section 1).

**A cheaper form of B, for completeness.** If the check only looks once more before it stops, PR3 would have run exactly the same: the change acts only where the old rule stops, and PR3 had no stop (`INFERENCE` from reading the code). One could keep PR3 and change P-210 (2) and
P-212 (5) instead. I do not recommend it: the new part of the rule would never have been used in a practice round.

*The disclosure of the false-stop risk is on `main` since 2026-12-24 as part of P-227; its draft row below is not entered again.*

## Annex 2. Draft rows (**not answered**; for `docs/DECISION_LOG.md` only after your answer)

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | **G4: D45 stage 0 runs before the D-3 fault smoke tours** (amends the order in P-201 (3), P-210 (3) and P-212 (6); nothing else in them changes). Reason: D45 bears on the release check (A7d, rule C2c), and D-3 must run on the code to be frozen (P-188 D-3 a), so a later change would mean a second D-3. What each D45 result means for the decision on the check is committed before D45 starts. The thresholds are not re-tuned on D45 (P-201 (2)) | ⟦not answered⟧ |
| P-⟦n⟧ | **Disclosure: the release check can stop a clean tour by mistake.** From recorded data (`RELEASE_CHECK_RISK_2026-12-24.md`, `1e0ed04a`): chance of at least one false stop in 20 new clean c1 tours about 23 % (bootstrap 0 to 53 %), most of it from one release (s28166 handoff 13). It also missed one of six recorded real drops (28143). Every G4 report says both. Known after PR3 and before the scored run | ⟦not answered⟧ |
| P-⟦n⟧, A | **G4: the release check stays as in P-198.** Decided after D45 stage 0 and with the false-stop risk known. A false stop in a scored clean tour fails it (P-183 D4) and G4 is then not passed (P-188 D-6 a) | ⟦not answered; one of A, B, C⟧ |
| P-⟦n⟧, B | **G4: the release check is changed to ⟦exact rule⟧, a loosening after PR3.** Amends P-198. PR3 is void as pilot of record (P-210 (2)) and stays reported. P-209 and P-210 (2) are amended to allow one fourth round: ten c1 tours, seeds ⟦from the reserve 28173-28199⟧, 10 of 10 to pass, no top-up. It becomes the base for the zero-diff check, the self-check record and the memory value (P-212 (5)). D-3 follows it | ⟦not answered; one of A, B, C⟧ |
| P-⟦n⟧, C | **G4: at most ⟦1⟧ of the 20 clean scored tours may end with "A7d: drop suspected", a loosening after PR3.** It counts only if the records show that B held the cube with both fingers throughout; every other stop or failure fails G4 as before. Amends P-183 D4. Scoring, verdict, second scorer and plan text are changed before the freeze; the robot program is not. Every pass is stated as "⟦n⟧ of 20, ⟦1⟧ false alarm allowed" | ⟦not answered; one of A, B, C⟧ |

*Sources:* `experiments/D58_pr3_rca/RELEASE_CHECK_RISK_2026-12-24.md` and `PR3_INDEPENDENT_LOOK_2026-12-24.md` (`g4-pr3-independent-look`, `1e0ed04a`); second calculation: `experiments/G7_techreport_checks/recompute_false_stop_2026-12-24.py` (`g7-techreport-update`); D45: `DESIGN.md`,
`STAGE0_READINESS.md`, `run_stage0.sh` (`g4-d45-inject`, `d086e72f`).
