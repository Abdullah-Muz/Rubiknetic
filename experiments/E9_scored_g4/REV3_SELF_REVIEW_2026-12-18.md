# Adversarial self-review of the G4 revision-3 candidate (2026-12-18)

**Status:** review note on branch `g4-freeze-prep`; UNSCORED; not a decision. Reviewed text:
`experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` as of this branch, read against `criteria.py`, `verdict.py`,
`run.py`, `scored_list.py`, `selfcheck.py` and the decision log rows P-186..P-199. Static reading only. Labels as
`CLAUDE.md`.

**Question asked:** could a skeptical reader find (1) a route by which a failing scored run is reported as passing, or
(2) a choice made after seeing data that the text does not disclose?

**Short answer (`INFERENCE`):** no route to a false PASS was found in the decided rules and the code: PASS needs every
scored trial to have a record that passes (zero tolerance), a failing or missing record cannot be turned into a pass by
any operator flag, and the scored seeds cannot be simulated before the freeze (smoke mode passes no scored seeds to the
seed guard, `run.py:1103`; a scored start refuses while `FROZEN` is False, `run.py:1311-1312`). The findings are about
**disclosure of post-pilot code changes**, **runs that end without a final verdict**, and **which verdict run is the one
of record**. Severity: High = could change what is reported as the G4 result; Medium = a reader could be misled or a
choice is not pinned before data; Low = clarity.

| # | Severity | Location | Finding | Proposed fix | Applied here? |
|---|---|---|---|---|---|
| F1 | High | §0.12 `post_pilot_changes` and the list of post-pilot choices | Both disclosures are keyed on DECISION_LOG entries. P-199 (2) allows scoring, report and documentation changes after a passing round 2, and P-187 N-R3-6 a allows runner, criteria and verdict changes; a commit that makes such a change without its own row would not be disclosed. `FACT`: `c5edce0` (this branch) changed when an NR1 NOT PASSED is final without a new row (it implements P-192 NR1 a). A criterion loosened after seeing PR2 behaviour would be the case a skeptic looks for. | At application, also list every commit from the pilot-of-record launch commit (`2276c24`) to the freeze commit that touches a `FROZEN_PATHS` file (`git log 2276c24..FREEZE -- <FROZEN_PATHS>`), each with the row or discrepancy item it implements and whether it can raise P(PASS). Needs the user's approval (it extends a FILL rule). | Added to §0.12 as a labelled `PROPOSAL` paragraph (no rule changed) |
| F2 | Medium | §5.6 INCOMPLETE; §7.3 "At most 5 resumes" | A scored run that stops with **no** failed record and fewer than 6 starts used (compute-cap stop, abandonment) has no final verdict: it stays INCOMPLETE (PROVISIONAL) forever. A reader could see "k of k judged tours passed" in an unfinished run. `FACT`: `verdict.py` never makes INCOMPLETE final; `--run-stopped` deliberately never changes a status (c5edce0). | Decide (DECISION_LOG row): an INCOMPLETE run that has stopped (compute cap or abandonment stated with `--run-stopped`) is **NOT PASSED, final**, missing records reported; then a (b) change in `verdict.py`. Alternative: keep INCOMPLETE but state in §5.6 that INCOMPLETE is never reported as, or alongside, a pass rate. | No (rule change) |
| F3 | Medium | §5.6 last sentence of INCOMPLETE; §7.4 "Every run is kept" | "The verdict of record is the one run after the run has stopped" does not say which one if the driver is run more than once after the stop (e.g. RERUN_REQUIRED, a later `--selfcheck` file, or a differing `--run-stopped` value). The verdict files are kept (exclusive create, no "latest"), but the text does not require them all to be reported. | State: the verdict of record is the **first** run after the stop with no pending input; the report lists every file in `verdict_runs/` with its status, inputs and flags; two runs after the stop with the same inputs and different statuses are reported and make the result INVALID pending review. | No (adds a reporting rule) |
| F4 | Medium | §7.3 "a tour lost this way is re-run, never scored as failed" | The operator can interrupt the run at any time; a tour lost to an interruption is re-run, not scored. In principle an operator watching a live log could stop a tour heading for failure. `INFERENCE`: the physics is deterministic per seed (§7.6), so the re-run reaches the same outcome; the protection is determinism, which is tested only on 33000/33001. | Report every interruption with the trial it hit, the time and (if any) the last op logged; if a re-run trial's outcome differs from what an interrupted partial log showed, report it. Optionally extend §7.6's bitwise check to every re-run-after-interruption trial whose partial files survive in `_interrupted/`. | No |
| F5 | Medium | §12 item 16 (A7d limits) | The P-184 (3) watch keeps the V0 rule (no re-check), a known false-alarm mechanism in D10 for A7d's own windows; §12 did not say so. | Disclose with the record count. | **Yes** (§12 item 16, `FACT` from the read-only record scan) |
| F6 | Medium | §7.8 / §7.6 real re-run record | Which record the freeze's real-simulation selfcheck re-runs is open (D10 vs pilot of record). If chosen after PR2 closes without a rule, the choice could favour a record known to reproduce. | Fix the rule before PR2 closes (open-items brief O-6: lowest-seed PR2 trial with a ledger line). | No (O-6) |
| F7 | Medium | §3.3 (2) clearance/edge checks | The text describes scored-mode clearance and allowed-edge checks of every hashed plan; `FACT`: not written on `main` (the text says so). A freeze without them would leave a stated check unimplemented. | Keep it in the §10 freeze checklist as blocking; or, if dropped, delete the claim by a row. | No (already flagged in §3.3 and §10) |
| F8 | Low | §6 compute cap | The cap is a logged STOP-AND-REPORT line computed as a lower bound; the runner does not stop itself and the PR2/D45 accounting is open. `INFERENCE`: a stop can only give NOT PASSED or INCOMPLETE, so it is no route to a false pass, but an operator could run past the cap unreported. | Decide O-5; report the compute line of every start and the elapsed time with the result. | Text already states the code behaviour (11eb92d) |
| F9 | Low | §5.6 NR1 `--run-stopped` | The operator could state `--run-stopped` before the run has really stopped. `INFERENCE`: harmless for the result: it only finalises a NOT PASSED that already has a failed scored record, and PASS is unreachable then; the flag is recorded in the verdict. | None beyond F3's listing. | n/a |
| F10 | Low | §7.6 seed guard | The scored-seed guard checks only that `RUNNER_ENV` is set (disclosed in §7.6); a person could set it by hand and simulate a scored seed from the command line before the freeze. | Disclosed already; at the freeze, state that no scored seed was simulated (search of `seq_dev`, `results` and logs for 33000-33999 trace files), as the unused-seed search of §3.4 does for the range. | No |
| F11 | Low | Appendix Y U-24 | Line-number citations into `seq_tour.py`, `run.py`, `criteria.py` were not re-checked against `aea37cc`. | The two 2026-12-18 notes cite current lines; re-check the candidate's remaining citations at application. | Partly (new citations only) |
| F12 | Low | §10 item 5 zero-diff marker | The FILL marker says "manifest's run code commit", P-196 says "launch commit". | Resolved in text: the application step checks that the PR2 manifest commit equals `2276c24`. | Yes (11eb92d) |

## Checks that found no loophole (`INFERENCE` from code)
- **Missing data:** a scored record missing a field, trace or `A7d_c2c` fails NOT_CHECKABLE (`criteria.py:550-553`
  and the per-criterion checks); a missing record is INCOMPLETE, never a pass.
- **Second verdict path:** a record carrying a `pass` key is INVALID (`STORED_PASS_RULE`).
- **Plan substitution:** every hashed plan must be byte-identical to its freeze-time recompile (`plan_provenance.py`),
  and skipped draws must reproduce their reasons; the compiler is a frozen path, so a compiler fix after seeing a
  scored draw voids PR2 (P-199 (2)).
- **Selfcheck keys:** 33000/33001 are fixed in `scored_list.RERUN_SEEDS` (R9) before the run.
- **Mode switching:** a smoke verdict is never a G4 verdict; smoke mode cannot simulate scored seeds; scored mode
  needs `FROZEN = True` and a clean committed tree.
- **Re-attempts:** P-188 D-6 a requires a fresh seed sub-block, a new revision and every attempt reported.
