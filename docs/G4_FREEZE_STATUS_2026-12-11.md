# G4 freeze status, 2026-12-11: what stands between now and the scored G4 run

**Status: `PROPOSAL`, not in force, not a decision.** Written 2026-12-11 (about 11:00-11:40 PST) against `main` `8b37d1d`
while the D10 pilot runs. Documentation only: no simulation, test or git write was run for it, and no other file was
changed. Every recommendation is a `PROPOSAL` for the user. An item counts as decided only where `docs/DECISION_LOG.md`
records it; the log ends at **P-185**. Commit hashes were checked with `git log` on 2026-12-11. Labels as `CLAUDE.md`:
`FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

Sources (long tables live there, not here): [roadmap brief](ROADMAP_DECISION_BRIEF_2026-12-10.md) ("brief", `3a114f0`),
[freeze-readiness proposal](../experiments/E9_scored_g4/FREEZE_READINESS_PROPOSAL.md) ("FRP", `90abc34`, addendum
`df310eb`), [draft revision 3 proposal](../experiments/E9_scored_g4/DRAFT_REV3_PROPOSAL.md) ("Rev3", `685af52`),
D31 `04a9baf`, D32 `9f8bd1a`, D33 `bb72068`, D35 `7528df2`, D36 `1f41221`, D37 `3b0fbfa` (incomplete),
[REPRODUCE](REPRODUCE.md) (`a49d119`, `5510530`), [licences](THIRD_PARTY_LICENSES.md) (`926a99f`, `8b37d1d`),
D28 README P-185 verification (`460cec1`).

---

## 1. Where we are

- **D10 pilot running** (`FACT`, `experiments/E9_scored_g4/pilot_d10/logs/start1.log`, `run/results/STARTS.txt`):
  start 1 at about 09:58 PST, commit `4c8a818…+smoke`, "6 of 6 trials to run", seeds 28145-28150 (P-183 D10), launched
  by `pilot_d10/run_pilot.sh` (start 1 killed after the first linked record, one automatic resume; any later
  interruption is left for review). No record had been written by 10:48. Modelled length about 16.6 h serial (brief §1,
  D28 wall model), so it should end **around 03:00 PST on 2026-12-12** (`INFERENCE`, not a measurement).
- **Verified before the pilot (`FACT`):** P-185 merge `de6b231`; P-185 (1) verification PASS `460cec1` (bitwise
  prefix-equal regressions 29899/28129 and TF2 28131, `indep_check` clean = poison on 193,262 steps); P-184 `indep_check`
  PASS `ec99c3d`; D10 plans compiled 6/6 `a01ce92`; trial list `734e6ad`; G4 tests (392 at `e3f58f0`; verdict/selfcheck
  39 + 1 opt-in real-sim test `19579f0`); G1 PASS 501 and G2 PASS 128/128 re-checked read-only `926a99f`.
- **Pilot frozen paths untouched since its start** (`FACT`, `git diff --name-only 4c8a818 8b37d1d`): only `NOTICE`,
  `docs/`, `tools/`, `tests/test_verify_tools.py` and the new D35/D36/D37 folders changed; none is in `run.py`
  `FROZEN_PATHS`. Untracked: `experiments/D38_carry_tolerance/` (running now) and the pilot's own `run/` folder.
- **Nothing on the G4 decision list has been answered yet.** No brief tier-1/tier-2 answer, N-R3 answer or rank-8
  decision is in the decision log.

## 2. Critical path to the scored run (ordered)

Who: **U** = user decision, **M** = main session (offline code/text, tests), **R** = machine run in WSL.

| # | What | Who | Depends on | Evidence / source | Status |
|---|---|---|---|---|---|
| 1 | D10 pilot completes (6 tours, kill + resume exercised, peak RSS per tour recorded) | R | – | P-183 D10, P-185 (1); `run_pilot.sh` | **running** since ~09:58 PST at `4c8a818` |
| 2 | Pilot report: `D36_pilot_report/report.py --name d10_pilot_final` (verdict/criteria, D8 pose reported only, kill/resume audit, `peak_rss_mb`, memory-rule candidates, stand contact per carry with rank 8 highlighted, carry slip vs 0.10 mm, D31 ledger rerun, turns vs oracle) | M | 1 | D36 README; tool done `1f41221` (27 tests, resume parts synthetic only) | pending |
| 3 | **Tier-1 answers** (brief #1-6). #1 (6 tours), #5 (launch procedure) and #6 (no state dump) are already in effect by the way the pilot was launched and only need recording; #2 (memory formula) and #4 (D8 judged?) decide how step 2 is read; #3 a (per-tour wait) is **not coded** in `run.py`, so choosing it means a runner change after the pilot | U | – (should have preceded 1, see §6) | brief §2 tier 1, §4 | pending |
| 4 | **Rank-8 carry decision**: keep greedy rank 8 (A `p97:n-x:y+y → n+y:y+z`) or add a carry-only stand gate | U | 2 (the three rank-8 `C2_carry` `robot_stand` counts) | D33 `bb72068`, D35 `7528df2`; numbers in §3 row G-1 | pending pilot data |
| 5 | **Tier-2 answers** (brief #7-18), **N-R3-1..9**, the D32 option (= N-R3-2), the G1 frozen-set drift, D38 tolerance | U | 2 for #15 and the D8 reading; D38 result | §3 below | pending |
| 6 | Code following the answers: `criteria.py` TBD constants (#9, #11, #4); branch (ii) in `analyze_faults` S1 and `criteria.tf5_latency` (#10); stored-pass clause (#7); reason table (#8); skipped-draw vocabulary (N-R3-8); carry values and 0.10 mm trigger in `verdict.py` (needs traces, N-R3-2); TF1 faulted-handoff rule (N-R3-1); per-tour memory wait if #3 a; stand gate in `Compiler.carry` if step 4 says so; tests | M | 3, 4, 5 | FRP §2-§4, §7; Rev3 R3-xx "Status" lines | pending |
| 7 | Scored list: compile 30 draws (533000-533019 clean, 533500-533509 fault) with the final allowed set; D6 5 % rule; D7 fault ops; `skipped_draws`; `scored_trials.json`; unused-seed search recorded (incl. draft §11 item 8) | M + R (~2.3 h on 3 workers, FRP 10.4) | 4, 6, #11-#13 | FRP 10.4, §8 step 8 | pending |
| 8 | **Revision 3 applied** to `PHASE_4_G4_PREREGISTRATION_DRAFT.md` (46 changes R3-01..R3-46, pilot results filled in, rank-8 outcome added; Rev3 predates D35) | M | 1 (draft is a pilot frozen path, N-R3-5 a), 3, 5 | Rev3 `685af52` | pending (must not be edited while the pilot can still resume) |
| 9 | **`FROZEN_PATHS` final** plus coverage test: add `verdict.py`, `selfcheck.py` and their tests (Rev3 R3-41 item 19); widen coverage roots; `FROZEN = True` only in step 12 | M | 6 | FRP §4 row `FROZEN_PATHS`, 10.3e; Rev3 R3-41 | pending (list is PROVISIONAL, `run.py:72`) |
| 10 | Review rounds on revision 3 + code until "ACCEPTABLE AS IS" (G2 needed 7, P-141) | U + reviewer | 8, 9 | FRP 10.8 | pending |
| 11 | **Seeds for the scored run**: block 33000-33999 decided (P-183 D3); the sub-blocks, hold parity and the two §7.6 re-run trials need the user's assignment (#12) | U | – | brief #12; FRP Q7 | pending |
| 12 | **Freeze commit**: approval recorded in `DECISION_LOG.md`; `FROZEN = True`; all tests with 0 skipped, one process per frozen G1/G2 test file (#16) | U approves, M commits | 7-11 | FRP 10.3g, addendum; Rev3 N-R3-4 | pending |
| 13 | **Selfcheck real-sim run** at the freeze commit: `G4_SELFCHECK_REAL_SIM=1` on a D10 pilot record (~3 h; doubles as §7.6 physics identity, N-R3-4 a). Regression and `indep_check` stand from `460cec1` only if #14/N-R3-6 zero-diff is approved, else about +2 h | R | 12 | `19579f0`; Rev3 N-R3-4, N-R3-6 | pending |
| 14 | **Scored run launch**: `run.py scored` in the **foreground of the user's own WSL terminal** (not a Claude Code background shell, not `setsid nohup`), one tour at a time (#15), ~78 h serial for 20 clean + 10 fault tours + 2 re-runs, ≤ 6 starts; `run.py` refuses with dirty frozen paths (`run.py:938-940`) | U launches | 13 | brief #5, §1 row 3; #18 cap ~5 machine-days | pending |

`INFERENCE`: if the pilot ends cleanly overnight and the user answers §3 in one message, steps 6-9 are offline work
(hours), step 7 adds ~2.3 h of compile, and the review rounds (step 10) set the pace.

## 3. Decisions waiting on the user

All recommendations are `PROPOSAL`. Letters refer to the brief's answer sheet (§4) or Rev3 §3.

| ID | Question | Recommendation (`PROPOSAL`) | Source |
|---|---|---|---|
| #1 | D10 size | a, 6 tours (already running) | brief §4 |
| #2 | Pilot peak RSS P → scored `min_free_mem_gb` | a: max(2.0, ⌈1.5 P⌉ to 0.5 GB). Disclose that the rule is registered after the pilot started | brief #2 |
| #3 | Low memory before a tour | a: wait (60 s polls, ≤ 6 h, logged) — now a post-pilot runner change; see N-R3-6 | brief #3 |
| #4 | D8 per-handoff pose (≤ 1 mm / 2°) | a: judged; pilot NOT_CHECKABLE → fix and rerun, FAIL → back to user | brief #4 |
| #5 | Launch in the user's own WSL terminal, foreground | yes | brief #5 |
| #6 | Full-state dump in G4 records | a: no (re-simulate for G5) | brief #6 |
| #7-#18 | Tier 2: stored-pass clause, reason table, pre-fault turns, TF5 branch (ii), fault n = 2, seed sub-blocks, no-eligible-op skip, zero-diff rule, concurrency 1, "0 skipped" split, tasks 1/7 to G6, ~5 machine-day cap | "tier 2: all as recommended" (7 yes, 8 a, 9 yes, 10 a, 11 a, 12 a, 13 yes, 14 yes, 15 a, 16 yes, 17 yes, 18 yes) | brief §2 tier 2, §4 |
| N-R3-1 | Pose-judge TF1's faulted handoff after its successful retry? | b: yes (stricter) | Rev3 §3 |
| N-R3-2 | Carry displacement 1-2 mm per carry (driver unknown) | A: report only + > 0.10 mm post-carry static-drift RCA trigger; reject B | Rev3 §3; D32 §3 |
| N-R3-3 | §7.6 scored re-run path | a: `selfcheck.py --as-runner-worker` as written | Rev3 §3 |
| N-R3-4 | "0 skipped" vs real-sim selfcheck test | a: run it at the freeze commit (~3 h) | Rev3 §3 |
| N-R3-5 | When to apply revision 3 | a: after the D10 pilot | Rev3 §3 |
| N-R3-6 | "Final code" for D10 = controller paths only (zero `git diff` pilot → freeze) | a | Rev3 §3 |
| N-R3-7 | D32 four-arm replay (simulation; driver of carry slip) | a: after the pilot, not blocking the freeze | Rev3 §3 |
| N-R3-8 | Skipped-draw reason vocabulary; D6 counts from the manifest | a | Rev3 §3 |
| N-R3-9 | D31 ledger update in the G4 report (reported only) | a | Rev3 §3 |
| G-1 | **Rank-8 carry** (A `p97:n-x:y+y → n+y:y+z`). Static no-hull stand clearance **0.9-1.2 mm** on all 13 compiled paths (same as excluded edge 6, 6/8 contacts); tracking deviation up to ~2 mm. Prior sim: 11 runs, 0 contacts, all on one right-knuckle path. The pilot's **3 uses** (`seq_528146` ops 4, 12; `seq_528147` op 4) are **left-knuckle paths never simulated before** (0.87, 0.87, 1.22 mm). Excluding it: 1000/1000 six-move draws still plannable, **+2.69 handoffs** (+0.21 modelled h) per draw; G6 +0.68/+0.74 h per t20 solve; pilot s28146/s28147 +0.10/+0.31 h; nothing becomes unplannable | **10 mm carry-only, no-hull stand gate in `Compiler.carry`** (any value in (1.2, 31.8] mm removes exactly rank 8; an all-motion or hull gate would make every draw unplannable). Final call after D36 §d; a pilot contact makes the case stronger, 0/3 does not remove it (0/14, Wilson upper ≈ 22 %) | D35 §3-§6; D33 |
| G-2 | D32 option | Same as N-R3-2 (A + trigger) | D32 §3 |
| G-3 | **G1 frozen-set drift.** G1's manifest (`2708ba4`) freezes all of `src`, `pyproject.toml`, `uv.lock`. Since then: P-149 lock/pyproject change (`4ce7c7a`) and `src/rubiknetic/cube_solve/` (`a49d119`, moved there to clear G2's drift). `E7 analyze.py` has no frozen-code check; `tools/verify_g1.py` reports it, reported only | Accept as additive (new package and lock additions only; G1 physics unchanged), recorded like P-149; keep `cube_solve` out of every G4 frozen path. Needs a log entry, not a code change | `tools/verify_g1.py:16-19, 289`; REPRODUCE §4 |
| G-4 | D38 carry end-grasp tolerance (`compile.carry` matches the end grasp at `atol 1e-6`; IK stops at 1e-6 rad, so D30 rank-3 downstream carries fail on residual 1.06-1.43e-6) | **Pending result** (D38 running, untracked). Early `FACT` from its log: the four D33 rank-3 landing cases pass at 1e-5..1e-3 and fail at 1e-6; 1e-5 admits ≤ 0.001°. Do not change compiler tolerance for G4 unless D38's `regress` phase shows the committed plans unchanged; if changed, change it before step 7 together with G-1 | D37 `3b0fbfa`; `D38_carry_tolerance/results/run_down.log` |
| G-5 | D37 resume (~2.5-4 h, memory-reaped once) | Not on the G4 path; after the pilot if wanted | D37 README |

## 4. Not on the critical path (produced 2026-12-10/11)

- G5/G6: `02d101b` facelets ↔ CubieCube validator (now `cube_solve`); `afdb8c6` two-phase solver + D29 + G6 plan draft.
- G5: `ef7d350` G5 plan draft (stages S0-S8, 16 open questions).
- G6: `609eebe` D30 edge value (ranks 1-3 cut modelled t20 solve 9.94 → 8.27 h).
- G6: `bb72068` D33 static pre-check of D30 ranks 1-4 (also the source of G-1).
- G5/G6: `4c8a818` D34 mid-tour replan feasibility (executor splice is the gap).
- G6: `3b0fbfa` D37 branch graph, incomplete; untracked D38 tolerance check.
- RL (P-168 R-3): `04a9baf` D31 ledger, no skill qualifies (e.g. handoffs 0/284, Wilson [0, 1.3 %]).
- G7: `a49d119` and `5510530` REPRODUCE.md and the G2 drift fix; `926a99f` read-only `verify_g1/g2.py` and the licence
  inventory DRAFT; `8b37d1d` NOTICE credits UFACTORY (checklist item 6).

## 5. Risks

- **Claude Code memory reaper.** It stopped G4 runs twice (D28 README; `49c989a`) and the D37 build today (`3b0fbfa`).
  The pilot has one automatic resume only. Whether the pilot is in a reaper-exposed shell is not known to this sheet
  (`ASSUMPTION`: launched from a WSL terminal per brief #5). An interruption is still handled by the runner's resume and
  costs a start.
- **Shared WSL memory.** The other project keeps running (P-185 (3)) and moved ~5.8 GB in 2 min (FRP §0). The pilot
  checks 2.0 GB free at start only; there is no per-tour wait. Side jobs also share memory: D38 is running now
  (VmHWM 538 MB), D35/D37 used ~0.6 GB each. `PROPOSAL`: no further MuJoCo-loading side jobs until the pilot ends.
- **Pilot resume integrity.** On resume `run.py` compares the manifest's frozen paths with HEAD (`run.py:647-649`). Any
  commit touching a frozen path (the draft, `run.py`, `criteria.py`, `seq_tour.py`, `src/rubiknetic/cube_logic` …) before
  the pilot ends would break the resume. Verified clean up to `8b37d1d`.
- **Pilot outcome may force a new revision.** A controller or threshold change found by the pilot goes back to the user
  and a new revision (draft §8 rule), possibly a new pilot.
- **Start cap.** 6 starts for ~78 h of scored run; each memory interruption uses one unless #3 a is coded.
- **CI.** The `test_scored_m7.py` order failure is handled by a separate process (`a49d119`); current CI status was not
  checked for this sheet (`UNVERIFIED`).
- **Review time.** G2 needed 7 rounds; the scored run cannot start before step 10 ends.
- **Licences.** Not a G4 blocker. G7 release blockers remain: GrabCAD cube terms unverified, UFACTORY G2 STEP has no
  licence; adding a licence field to `pyproject.toml` is a G1 frozen-path edit (licences §4 item 8).

## 6. Inconsistencies found between sources (for the record)

1. Brief tier 1 is "needed before the D10 pilot" and #2's rule was to be "registered before the pilot"; the pilot
   started at `4c8a818` with no tier-1 answer recorded and without #3 a's wait loop (`run.py` has no polling code).
2. D33 asks for the rank-8 choice "before the D10 pilot"; D35 calls it a "post-pilot decision". The pilot ran as
   compiled (D33 option a by default, not by decision).
3. Rev3 (§5) says D33 is "untracked … not read"; D33 was committed one minute earlier (`bb72068`, Rev3 written at
   `9f8bd1a`). Rev3 has no change for rank 8 or D35.
4. D33 calls the rank-3 downstream failure an "IK branch issue"; D37/D38 show it is the 1e-6 end-grasp tolerance.
5. Two rank systems are in use: D33/D30 "rank 3" (candidate reorient `n-x:y+y → n-y:y+z`) is not D35's "allowed, rank
   3" (greedy rank, `n-y:y+z → n-x:y+y`).
6. REPRODUCE §4.2 says G2's drift is resolved (`a49d119`), while REPRODUCE §8 item 3 still lists it as open; the fix
   (moving modules into `src/rubiknetic/cube_solve`) creates G1 drift, since G1 freezes all of `src` (G-3).
7. FRP §4 recommends `setsid nohup`; brief #5 corrects this to a foreground terminal (`setsid nohup` killed earlier
   tours). FRP §1/§8 still list the merge, P-184 `indep_check` and runner messages as open (done; brief C12, Rev3 R3-41).
8. The task framing's "1.2 mm" is D33's figure; D35 gives 0.9-1.2 mm, and two of the pilot's three rank-8 carries sit at
   the 0.87 mm minimum.
