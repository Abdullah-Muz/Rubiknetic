# README status text after PR2: draft with PASS and FAIL variants (2026-12-19)

**Status: `PROPOSAL` (draft text, not applied to `README.md`). No PR2 result is filled in.** Written on branch
`g4-postpilot-prep` while the round-2 pilot PR2 was still running; nothing under `pilot_r2/run/` or `logs/` was read.
Every `⟦...⟧` is a blank to fill from the D36 report `pr2_pilot_final` and the PR2 DECISION_LOG row (both after the
pilot); every number outside the blanks is a `FACT` already recorded (P-193 to P-200, `pilot_r2/README.md`). Pick one
variant after the P-200 (1) pass rule has been applied (`docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md` A4) and the user
has approved the DECISION_LOG row; the README change itself follows the user's standing commit rule for `main`.

What changes in `README.md` (line numbers at `main` `da155ab`):

| Place | Now | Change |
|---|---|---|
| line 9 badge text | "G4 multi-move work in unscored development" | variant text below |
| Phases table, row 4 (line 57) | "first pre-freeze pilot failed (2/6 ...); second and last pilot round planned" | variant text below |
| heading line 87 | "Current status (2026-12-13)" | "Current status (⟦date of the README update⟧)" |
| Phase 4 bullets "Fixes ..." and "Next ..." (lines 164-174) | fixes "in verification", second pilot "planned" | replaced by the variant's bullets below; the first-pilot bullet (lines 152-163) stays as written |
| "Not yet done" (lines 185-189) | "any scored G4 run ..." | variant text below |

---

## Variant PASS (P-200 (1) rule met: run COMPLETE, every tour passed, kill-and-resume PASS, D8 PASS)

**Line 9:**
> **Simulation research in progress · G1 cube physics passed · G2 two-arm contact turning passed (simulation) · G3 RL
> closed as a neutral comparison · G4 pre-freeze pilot passed (unscored); scored run not yet done · No cube solve
> claimed**

**Phases table, row 4 status:**
> **In progress** (since 2026-12-02): unscored; first pre-freeze pilot failed (2/6, 2026-12-12), fixed; second and
> last pilot round passed (⟦n⟧/10, ⟦date⟧); pre-registration not yet frozen; no scored result

**Phase 4 bullets replacing "Fixes ..." and "Next ...":**
> - **Fixes, merged before the second pilot:** every planned arm motion must start where the previous one ended
>   (0.2 rad tolerance); a start check, speed limits and a cube-loss check for carries; a drop check that re-checks a
>   reversed or rising force reading 0.15 s later (fail-safe stop after 0.6 s); two diagnostic logs trimmed to cut
>   memory growth. A regression run with the fixes was bit-identical to the earlier runs.
> - **Second pre-freeze pilot passed (⟦date⟧, unscored).** Ten tours on fresh random six-move sequences (seeds
>   28151–28160, committed before the run; half held "c1", half "straddle"): **⟦10⟧/10 passed** the draft G4 criteria
>   with zero tolerance. ⟦n_turns⟧ turns matched the independent cube-state oracle; the per-handoff cube-pose check
>   passed on ⟦n_handoffs⟧ handoffs (max ⟦mm⟧ mm / ⟦deg⟧°); the deliberate kill-and-resume of the runner worked again.
>   Drop-check re-checks: ⟦n_recheck⟧, fail-safe stops: ⟦n_failsafe⟧; carry-loss stops: ⟦n⟧. ⟦If any: "⟦k⟧ carries
>   exceeded the 0.10 mm drift trigger; their trace analysis is reported with the result."⟧ Peak memory per tour
>   ⟦MB⟧ MB. It is still development evidence: the pilot is not the scored run, and its seeds are not used again.
> - Operational note: after the deliberate stop, the launcher's log pipe hung for 2 h 20 min (a left-over worker
>   process kept it open); the runner itself was unaffected and resumed correctly. The launchers were fixed.
> - **Next:** five fault smoke tours (one per injected fault kind) on the code to be frozen, injected-drop tests for
>   the known detection gap (if approved), the scored trial list, the revision-3 pre-registration and its review
>   rounds, then the freeze and the scored run (20 clean + 10 fault tours, about 80 h). After this pilot, only scoring,
>   report and documentation changes are allowed without a new pilot, and no further pilot round is allowed.

**"Not yet done" paragraph:**
> **Not yet done:** the scored G4 run (the pre-registration is not frozen), camera-based state (Phase 5), complete
> solves (Phase 6) and the evaluation release (Phase 7). No autonomous cube solve is claimed. ⟦Keep the G6
> feasibility sentence, updated with the pilot's per-operation failure rate if the D36 report gives one: "a complete
> solve needs about 100 robot operations ..."⟧

---

## Variant FAIL (P-200 (1) rule not met: at least one tour or check failed, run COMPLETE)

**Line 9:**
> **Simulation research in progress · G1 cube physics passed · G2 two-arm contact turning passed (simulation) · G3 RL
> closed as a neutral comparison · G4 pre-freeze pilots failed (unscored); next step under review · No cube solve
> claimed**

**Phases table, row 4 status:**
> **In progress, under review** (since 2026-12-02): unscored; both pre-freeze pilot rounds failed (2/6 on
> 2026-12-12; ⟦n⟧/10 on ⟦date⟧); no further round is allowed without a new decision; pre-registration not frozen; no
> scored result

**Phase 4 bullets replacing "Fixes ..." and "Next ...":**
> - **Fixes, merged before the second pilot:** (as in the PASS variant, first bullet).
> - **Second pre-freeze pilot failed (⟦date⟧, negative result kept).** Ten tours on fresh random six-move sequences
>   (seeds 28151–28160, committed before the run): **⟦n⟧/10 passed** the draft G4 criteria with zero tolerance.
>   What held: ⟦e.g. turns matching the oracle, per-handoff pose check, kill-and-resume — fill only what the report
>   shows⟧. What failed: ⟦one line per failing tour or check, with its cause as the report and the root-cause analysis
>   state it; mark causes not yet analysed as "under analysis"⟧. ⟦If the first pilot's failure modes did not recur,
>   say so with the counts: "no false drop alarm and no carry loss in ⟦n⟧ releases and ⟦n⟧ carries".⟧
> - Operational note: (as in the PASS variant).
> - **Next:** the decision log allows at most two pilot rounds before the freeze, so no third round follows
>   automatically. A root-cause analysis of the failed tours is under way; what happens next (stop G4 with a negative
>   result, or a new revision) is the project owner's scope decision. Both pilots are reported in full.

**"Not yet done" paragraph:**
> **Not yet done:** any scored G4 run (no pre-registration was frozen), camera-based state (Phase 5), complete solves
> (Phase 6) and the evaluation release (Phase 7). No autonomous cube solve is claimed. ⟦G6 feasibility sentence with
> the second pilot's per-operation failure rate, if the report gives one.⟧

---

## Variant INCOMPLETE (not for publication)

If the D36 report says `INCOMPLETE`, leave `README.md` unchanged until the user has chosen a manual resume or
abandonment (P-188 O-2); a README must not show "k of k judged tours passed" for an unfinished run (self-review F2).

## Checks before applying either variant (`PROPOSAL`)

1. Every filled number traces to `pr2_pilot_final.json` (field named in the brief template A4) or the DECISION_LOG row.
2. The words "passed"/"failed" for PR2 follow the P-200 (1) outcome exactly; a carry-drift trigger trip alone does not
   change the variant (P-200 (1)).
3. The AI-reviewer sentence (lines 91-92, P-200) stays.
4. Media: a G4 tour GIF (D50, D10 seed s28146) may be added under the Phase 4 bullets only if its re-run passed
   (`experiments/D50_tour_gif/README.md`); it shows a development tour, not a PR2 or scored tour, and the caption must
   say so.
