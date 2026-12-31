# Cross-gate decision register, 2026-12-19

**Status: `PROPOSAL`.** One deduplicated list of every open user decision found in the G4, G5, G6, G7, paper and
privacy documents named below. Nothing here is decided. No decision log, specification or source document was edited.
Recommendations are copied from the source document (cited) unless marked "this register". Labels as `CLAUDE.md`.

**Sources** (read 2026-12-19; branch and commit given where the file is not on `g4-postpilot-prep`):
- G4: `docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md` (Part B, "the template"); `docs/G4_STATUS_DOCS_AUDIT_2026-12-19.md`;
  `experiments/E9_scored_g4/POST_PR2_MERGE_PLAN.md` §6; `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` (O-1..O-9; branch
  `g4-freeze-prep`, `9c76097`); `experiments/E9_scored_g4/fault_smoke_d3/README.md` (D-3 option A/B and open questions;
  branch `g4-launcher-fix`); `experiments/D45_drop_injection/DESIGN.md` §9.
- G5 (read-only): `experiments/D47_g5_perception/G5_FEASIBILITY_DESIGN.md` §10 rows 1-28 and
  `G5_PREREG_OUTLINE_DRAFT.md` §8 Q-A..Q-Z (branch `g5-perception-kickoff`, `37aeb9a`). Each Q is the same question as a
  §10 row; both IDs are given.
- G6 (read-only): `experiments/D49_g6_offline/G6_PREREG_OUTLINE_DRAFT.md` Q-1..Q-21 (branch `g6-offline-tools`,
  `55a56a3`) and `experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` §4 D-1..D-9 (`main`). Another worker is
  writing a G6 decision brief on `g6-offline-tools`; when it lands it supersedes the G6 rows here.
- G7: `docs/G7_PLAN_DRAFT.md` §7 G7-1..G7-9 (branch `g7-repro-guide`, `ff585c1`); `docs/RELEASE_READINESS_2026-12-18.md`
  §5 D1-D9.
- Paper: `docs/paper/REVIEW_DRAFT3.md` §3 (local branch `paper-draft3`, read with `git show`).
- Privacy: `docs/PRIVACY_REDACTION_PLAN.md` (local branch `privacy-username-redaction`, read with `git show`).

**Columns.** *Decide by*: **now** (before PR2 ends, about 00:00-05:00 UTC 2026-12-20, because the first post-PR2 step
uses it); **after PR2** (once PR2's outcome is known, before D-3 / the freeze work); **at G4 freeze** (revision 3 /
freeze review); **before G5 prereg** / **before G6 prereg**; **later** (release, paper submission, not time-bound by a
gate). *DL row*: whether the answer needs a `docs/DECISION_LOG.md` row (yes = it changes or sets a rule, a scope, an
approval or a record; no = a working choice the brief or a README can record).

**Deduplication.** Where two documents ask the same question, one row carries both IDs: D-3 option A/B = merge plan §6
finding 2 = template B1 #2; run.py's class under option B is part of O-9; G5 §10 row n = outline Q-x; D48 D-n = G6 Q-n
as listed; RELEASE_READINESS D1/D2 = paper anonymity / repository visibility.

---

## Counts

| Decide by | Rows |
|---|---|
| now | 7 |
| after PR2 | 21 |
| at G4 freeze | 10 |
| before G5 prereg | 26 |
| before G6 prereg | 16 |
| later | 18 |
| **total** | **98** |

**Five most urgent** (this register's reading of the "now" rows): R-01 merge set for the first post-PR2 step, R-02 D-3
frozen-path check option A/B, R-03 the corrected controller-path list (16 → 41 entries), R-04 run.py's class under
option B (with O-9), R-05 the post-PR2 brief template as the form of the brief.

---

## Register

### Now (before PR2 ends)

| id | gate | question in plain words | options | recommendation | blocks what | DL row |
|---|---|---|---|---|---|---|
| R-01 | G4 | Approve the merge set and order for the first step after PR2 (`g4-launcher-fix`, then `g4-pr2-report`; template A2) and the later set (A9: `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`) | merge as rehearsed / change order / hold | merge as rehearsed (merge plan §7; no conflicts in either order) | the PR2 report (A2), D-3, the freeze | yes (merges of frozen-path work) |
| R-02 | G4 | D-3 launcher frozen-path check: which frozen differences may exist between the PR2 launch commit and D-3 (fault_smoke_d3 README option A/B = merge plan finding 2 (a)/(b)/(c) = template B1 #2) | A: all 82 frozen paths identical (D-3 before `g4-freeze-prep`) / B: controller paths identical, listed scoring/report/doc paths may differ (`frozen_check.py`, `bdb4ebc`) / override by hand | **B** (merge plan finding 2 (a); P-199 (3) "on the code to be frozen") | D-3 launch; `g4-launcher-fix` merge content | yes |
| R-03 | G4 | Adopt the corrected controller-path list: `tools/post_pilot_check.py` `CONTROLLER_PATHS` grows from 16 to 41 entries (adds D17 hold/turn, D16 grip_probe, P2 build_model and the E7/E5/E4/E1, D8, D10/D11/D13, ER9/ER7 chain that layout.py loads at simulation time; branch `g4-launcher-fix`, `tools/sim_import_graph.py`) | adopt (stricter zero-diff rule in runbook step 7, the checker and option B) / keep 16 and rely on option B's "other" class | **adopt** (this register; every added file is frozen and unchanged since `2276c24`, so nothing is refused today) | runbook step 7 zero-diff; D-3 option B | yes (changes the zero-diff rule's list, P-187 #14 a / R3-79 a reading) |
| R-04 | G4 | run.py runs inside the simulation worker (spawn re-imports it, run_job drives seq_tour) but is not a controller; option B lists it as allowed to differ. Keep it there? (part of O-9) | keep on ALLOWED_TO_DIFFER with a content review of its diff (docstring only in `g4-freeze-prep`) / treat as a controller path (D-3 refused after `g4-freeze-prep`) | keep allowed, with the diff reviewed before launch (this register; O-9 A) | D-3 launch | with O-9 (R-15) |
| R-05 | G4 | Use the post-PR2 decision-brief template (PASS / FAIL / INCOMPLETE skeletons, A1-A10 steps) as the form of the post-PR2 brief | adopt / other form | adopt | the post-PR2 brief | no |
| R-06 | G5 | Was G5 preparation in parallel with the G4 freeze authorised (§10 #1 = Q-A)? D47 steps 1-8 have run unscored; the design still lists it as open | record yes for unscored S1-S5, one MuJoCo process, memory rule / pause G5 until G4 sign-off | record yes (§10 #1), as for D21/D27/D47 | further D47 rendering while PR2 runs | yes |
| R-07 | G6 | D48 D-5 "what to build now" (offline G6 runner/verdict/compile tools): D49 has built them (104 tests). Record it | record a (built, nothing under frozen paths) / b wait | record a (D48 D-5) | G6 S0b-S3 tooling | yes |

### After PR2

| id | gate | question in plain words | options | recommendation | blocks what | DL row |
|---|---|---|---|---|---|---|
| R-08 | G4 | PR2 DECISION_LOG row wording (template A7, B1 #20 / B2 #7) | – | write from the A4 fields | everything after PR2 | yes |
| R-09 | G4 | If PR2 FAILS: approve the RCA scope (read-only analyses; which replays, machine time) | – | (blank in template) | RCA | yes |
| R-10 | G4 | If PR2 FAILS: scope after the RCA (stop G4 with a negative result / new revision with a controller change and an exception to P-193 (e) / re-scope) | three options | after the RCA | all further G4 work | yes |
| R-11 | G4 | If INCOMPLETE: manual resume or abandonment; and does an abandoned PR2 count as a failed round 2 under P-199 (2)? | resume / abandon; counts / does not | (blank; not decided anywhere) | the PR2 outcome | yes |
| R-12 | G4 | O-1 A7d watch rule | A: V0 as coded / B: C2c re-check (controller change, voids PR2) | **A** | freeze text | yes |
| R-13 | G4 | O-2 C2c release-end fail-safe (not named in P-198) | A: confirm as coded / B: remove (voids PR2) | **A** | freeze text | yes |
| R-14 | G4 | O-8 D-3 details (1)-(8): order/compile timing, hold c1 vs straddle, 28143 and P-193 (b), failed-compile replacement, R3-59 real-worker audit hook, trial order and label `D3F`, commit, D-3 if PR2 fails | per O-8 | (1)a (2)a (3)a (4)a (5)b if O-9 A else a (6)a (7)a (8)a | D-3 | yes |
| R-15 | G4 | O-9 scope of P-199 (2) for runner / tool code (run.py, selfcheck, integrity, freeze tools, plan_provenance) | A: clarify (non-controller code may change if the controller zero-diff and a bitwise regression hold) / B: literal (no runner change without a new pilot) | **A** | O-4, O-8 (5), R-04 | yes |
| R-16 | G4 | D45 stage 0 approvals (DESIGN §9 items 1-3, 6, 7): machine time (stage 0 about 5.5 h quiet / 13 h loaded), the `inject.py` wrapper with read-only audit hooks, the B-E_z force-setting hook, ground-truth definitions and falsifiers, the trial list; and what a missed or late injected drop changes (P-198 states none) | approve stage 0 / defer / drop | (blank in template; P-198: before the freeze, meaningful mainly on PASS) | D45 stage 0 | yes |
| R-17 | G4 | D50 tour GIF: run now (A10 order) and publish to `docs/media/` only if the re-run passes | run / defer | (blank in template) | README media | no |
| R-18 | G4 | Machine-time order after PR2 (template A10 table): D-3 first, D45 stage 0, D50, G6 S1 compile (D48 D-8 = G6 Q-15), C13 throughput probe (D48 D-1 = G6 Q-19) | as A10 / other | D-3 first (critical path), then D45 if approved; S1 compile when no tour runs | machine use for about a week | no |
| R-19 | G4 | How to update the two G4 status documents (`G4_FREEZE_STATUS_2026-12-11`, `G4_OPEN_DECISIONS_2026-12-12`) | dated "after PR2" section / one-line "superseded by" note | the one-line note (status audit: less work, no third copy) | documentation only | no |
| R-20 | G4 | Record PR2's scored `min_free_mem_gb` (O-7, rule decided by P-200 (2)) and confirm the selfcheck key (O-6, rule decided by P-200 (3)) | – | record A5's value and A6's key | freeze text | yes (values) |
| R-21 | G6 | S1 full-solve compile timing (D48 D-8 = Q-15) | after PR2, no tour running, `--dry-run` first / later | after PR2 | G6 budget inputs | yes |
| R-22 | G6 | Parallel throughput probe (D48 D-1 = Q-10, Q-19): one machine-day of identical unscored dev-seed tours at c = 1, 2, 4 | run after PR2 and its report / plan at c = 1 / run G6 at c = 4 untested | run (a); c = 1 until then | G6 block size and calendar (27 vs 7-19 machine-days per 100 solves) | yes |
| R-23 | paper | Venue: IROS 2027 (deadline Mar 1, 2027; 2027 page limit and review model `UNVERIFIED`) or IEEE RA-L (rolling, double-anonymous) | IROS / RA-L / other | (blank in REVIEW_DRAFT3 §3; the PR2 outcome enters the draft either way) | anonymisation work, template conversion | yes |
| R-24 | paper / privacy | Repository vs anonymity: the public, named repository defeats double-anonymous review (RELEASE_READINESS D1) | keep public and withhold the link / anonymised mirror / move paper sources private | decide with R-23; an anonymised mirror if RA-L or a double-blind IROS (RELEASE_READINESS D1, venue rules `UNVERIFIED`) | submission | yes |
| R-25 | paper | How a PR2 failure (if any) enters the draft (negative-result section beside D10; template B2 #6) | – | (blank) | paper draft 4 | no |
| R-26 | privacy | Windows user-name redaction branch `privacy-username-redaction` (`d9c8e4b`, 17 tracked files incl. a `docs/DECISION_LOG.md` hunk and the `MANIFEST.json` hash issue; local only) | merge / keep local / drop | (blank in template; the plan advises against history rewrite) | none technical; needs approval for the DECISION_LOG hunk | yes |
| R-27 | G4 / G5 / G6 | Merge G5 and G6 work before or after the G4 freeze (their `tests/` files join the freeze REST group; a later rendering or skipping test would fail it) | before / after | after the freeze, or keep their tests pure Python with no skips (merge plan finding 3, `INFERENCE`) | the freeze test run | no |
| R-28 | G4 | Review-1 code items still open on `main` (scored-mode plan checks of clearances and allowed edges, §3.3 (2); the `AuditedSim` test, §7.7): implement before the freeze or waive | implement / waive with reason | (not given; open-items brief "Other open items") | freeze review | yes |

### At G4 freeze (revision 3 / freeze review)

| id | gate | question in plain words | options | recommendation | blocks what | DL row |
|---|---|---|---|---|---|---|
| R-29 | G4 | O-3 scored records must carry `online_rules["A7d_c2c"]` | A: required / B: not | **A** | revision 3 | yes |
| R-30 | G4 | O-4 independent continuity gate for scored plans | A: freeze step / B: + start-time rule / C: compiler only | **A** | scored list | yes |
| R-31 | G4 | O-5 compute-cap accounting | A: D10 + scored only / B: every G4 run / C: wall-clock limit | **A** | scored run | yes |
| R-32 | G4 | F1: list every `FROZEN_PATHS` commit `2276c24..FREEZE` in §0.12 with its row and P(PASS) effect | adopt / not | adopt | revision 3 | yes |
| R-33 | G4 | F2: a stopped INCOMPLETE scored run with no failed record | NOT PASSED, final (then a verdict.py change) / never reported with a pass rate | first option | verdict.py, revision 3 | yes |
| R-34 | G4 | F3: verdict of record = first verdict run after the stop with no pending input; list every `verdict_runs/` file | adopt / not | adopt | revision 3 | yes |
| R-35 | G4 / G6 | Retry budget for full solves (G6 Q-11, C7; D48 D-7 recovery scope a): change `seq_tour.py` and `criteria.py` together after G4 sign-off, or a G6-own thresholds check | change after sign-off / G6-own check | the user picks (Q-11); no recovery beyond A2/I1 for the first block (D-7 a) | G6 S3 | yes |
| R-36 | G4 / G6 | Seed-guard path for registered G6 blocks (G6 Q-16): reuse the G4 scored-seed path and marker (`runner_seeds`, no frozen edit) or change `SEEDS_OK` / add a G6 marker | runner_seeds at G4 sign-off / frozen edit | `"dev"` for S3; decide the registered-block path at G4 sign-off (Q-16) | G6 registered blocks | yes |
| R-37 | G4 | D45 stage-0 extras (DESIGN §9 items 4-5): fork amortisation; A' and C-E_z fault branches in `b_receive` (controller path) and lifting P-181's guard in a dev wrapper, only if stage 0 shows the need | approve if needed / no | only after stage 0 (DESIGN §9) | D45 later stages | yes |
| R-38 | G4 | Hold for D-3: P-188 D-3 a fixes c1, so the straddle fault path is not exercised at the frozen code (README question 2; part of O-8 (2)) | keep c1 / add straddle tours | keep c1 (O-8 (2) a) | freeze evidence | with R-14 |

### Before G5 pre-registration (all from `G5_FEASIBILITY_DESIGN.md` §10; outline Q in brackets)

| id | gate | question in plain words | options | recommendation | blocks what | DL row |
|---|---|---|---|---|---|---|
| R-39 | G5 | Camera hardware model (#2, Q-B) | ideal RGB / + noise, blur, distortion / + depth | RGB pinhole + noise and blur as held-out axes; no depth | S2, claim wording | yes |
| R-40 | G5 | Number and placement of fixed cameras (#3, Q-C) | rig3 / rig3 + low (B) / more | option B (four fixed cameras) | S2 | yes |
| R-41 | G5 | Wrist cameras (#4, Q-D) | no / ablation only / baseline | ablation only | S2 | yes |
| R-42 | G5 | Image resolution (#5, Q-H) | 640×480 / 1280×960 | 640×480 | render cost | yes |
| R-43 | G5 | Camera definition (#6, Q-I) | free cameras / MJCF `<camera>` (model change) | free cameras + versioned calibration file | model freeze | yes |
| R-44 | G5 | Tools (#7, Q-J) | numpy only / OpenCV (pinned) | numpy; OpenCV only if S1 needs PnP, as a separate approved dependency | dependencies | yes |
| R-45 | G5 | Compute budget (#8, Q-O) | cap per stage | ≈ 2 compute days for S1-S5; closed loop sized after S7 | machine time | yes |
| R-46 | G5 | Observation schedule (#9) and clean-tour rule (Q-E) | O0-O5 / fewer; camera-triggered SAFE_STOP counts as a tour failure | O0-O5, no extra motion; REOBSERVE allowed and reported | S3, G4/G6 interplay | yes |
| R-47 | G5 | Recovery tier (#10, Q-F) | tier 1 detect + SAFE_STOP / tier 2 retry, replan | tier 1 for v1 | G6 recovery | yes |
| R-48 | G5 | Scrambled starts (#11, Q-K) | recolouring / posed scramble with settle check / robot-executed | evaluate the posed-scramble setup with a physics settle check; disclose | S7/S8, G6 D-3 link | yes |
| R-49 | G5 | Pass reading (#12, Q-G) | 0 confident-wrong + abstention cap + 0 missed injected faults / accuracy % | first option | prereg pass line | yes |
| R-50 | G5 | Runtime-input rule (#13, Q-M; #22, Q-U) | keep P-181 R1 / add camera images and robot FK (never cube bodies) | amend P-181 R1 for G5: camera images and robot FK | prereg §3 | yes |
| R-51 | G5 | Converter/validator location and verdict-side check (#14, Q-N) | `src/rubiknetic/perception` + D27 `legality.py` / under `cube_logic` (G2-frozen) | `perception` + D27 check | code layout | yes |
| R-52 | G5 | Seeds (#15, Q-L) | which dev material is reused; fresh blocks | 29800-29809 stay dev; fresh registered blocks for S7/S8 | seed registry | yes |
| R-53 | G5 | Alignment search range (#16, Q-P) | ±7 / ±9 px / larger with alias check | ±7 px with the alias check (built) | estimator freeze | no |
| R-54 | G5 | Completion cap (#17, Q-Q) | 6 / 8 / more | 8 | estimator freeze | no |
| R-55 | G5 | Misaligned-layer threshold (#18, Q-R) | ≥ 6° / lower / with magnet-settle wait | ≥ 6°, measure re-centring in S4 first | S4 | no |
| R-56 | G5 | Facelet hazards before S2 (#19, Q-S): occlusion mask, saturated-channel rule | build both (done in step 6) | record as built | – | no |
| R-57 | G5 | Saturation-rule strength and exposure control (#20, #24; Q-T) | rule as frozen / tighter / off / auto-exposure emulation (metering render) / HDR (model change) | keep the rule for S2; evaluate auto-exposure emulation in S2 (needs R-39) | S2 bright condition | yes (camera model) |
| R-58 | G5 | Occluder model (#21, Q-V) | rendered geometry / physical incl. hidden pads / hulls | the geometry the camera can see | prereg §5 | no |
| R-59 | G5 | Abstention budget (#23) | report only / cap per reason | report by reason in S2; caps after S3 | S2/S3 | no |
| R-60 | G5 | Saturated-pair resolution variant (#25, Q-W) | `pair_domain_hue` / `pair_domain` | `pair_domain_hue` | estimator freeze | no |
| R-61 | G5 | Layer-offset test role (#26, Q-X) | evidence only / gating | evidence only until S3/S4 measure clean-turn offsets | S3/S4 | no |
| R-62 | G5 | S3 gating policy and REOBSERVE meaning (#27, Q-Y) | per S3 note | stop only on confident faults; abstentions defer | S3 | yes |
| R-63 | G5 / G6 | Per-check false-alarm target for G6 (#28, Q-Z) | f per gating check | f ≤ 5e-4, claimed only with ~6,000 clean checks | G6 claims | yes |
| R-64 | G5 | S2 single-instant identification line (≥ 50 % under interpolation visuals; DEV 3/8 today, "at risk") | keep / lower / rely on fusion (S3) | RCA from images first; then exposure control or fusion (outline §5) | S2 | yes |

### Before G6 pre-registration (G6 Q-n; D48 D-n where it is the same question; see the G6 brief when it lands)

| id | gate | question in plain words | options | recommendation | blocks what | DL row |
|---|---|---|---|---|---|---|
| R-65 | G6 | Solver (Q-1; P-148 (b)) | in-house two-phase, verified by both models / other; no GPL | in-house two-phase baseline | S1 | yes |
| R-66 | G6 | Solution choice (Q-2) | A shortest within stage policy / B re-rank by planner cost | A; B only as a reported comparison | S1 | yes |
| R-67 | G6 | Stage policy (Q-3): stage S L_s ≤ 10, stage R target 20 with time ladder, accept a verified 21; the recorded solution is authoritative | as proposed / other | as proposed | S1-S3 | yes |
| R-68 | G6 | Stages and scramble length (Q-4 = D48 D-4) | random-state / short / both, short first | both, short first (stage S reported as short-scramble) | claim wording, compute | yes |
| R-69 | G6 | Failure-reason rule (Q-5): first-failed-op reason with SAFE_STOP refinement; carry drop label | `HANDOFF_FAILURE`/`carry_drop` / new `CUBE_DROPPED` label | first; or approve the new label | verdict | yes |
| R-70 | G6 | Pass shape (Q-6; D48 D-2 evidence route) | H1 existence + H3/H4 zero tolerance + H2 k/N exact interval / success-rate threshold / per-op extrapolation | first (no rate threshold in v1; solve-level evidence) | prereg | yes |
| R-71 | G6 | Compile-failure fallback (Q-7) | next draw r + 1 (outside N) / next solver alternative | next draw | trial list | yes |
| R-72 | G6 | Seed block and draw rule (Q-8) | seeds 34000-34999, draw = s + 700000 + 1000 r, after a P-196-style audit; §8 as tracked registry | as proposed | seed registry | yes |
| R-73 | G6 | Compute caps (Q-9) | S1 ≤ 9 CPU-h; S3 ≤ 60 machine-h; scored after S3 | as proposed | machine time | yes |
| R-74 | G6 | Storage (Q-12 = D48 D-9) | arrays outside git with SHA-256 ledger for blocks > 10 solves / commit everything / git LFS | outside git + off-machine copy, keep all arrays | release (G7) | yes |
| R-75 | G6 | Recolouring wording (Q-13 = D48 D-3) | "colour-solved (recoloured start)" / physical scrambled assembly / robot-executed scramble | recolouring, worded as colour-solved | every G6 claim | yes |
| R-76 | G6 | First solves before G5 (Q-14) | yes, "G6 preparation", simulator-truth input, labelled / wait for G5 | yes | S2-S3 | yes |
| R-77 | G6 | Compute-cap semantics (Q-17): runner stops itself before a trial that would cross the cap (implemented) vs G4's operator-triggered line | self-stop / operator | self-stop | runner | yes |
| R-78 | G6 | Per-solve wall cap (Q-18) | flag only (implemented) / watchdog terminates (interruption or `CPU_TIMEOUT` record) | flag only for S2-S3; decide before a registered block | runner | yes |
| R-79 | G6 | S2 partial-solve path (Q-20) | `seq_tour.py --stop-after` dev run / G6 runner | seq_tour command line, unscored | S2 | no |
| R-80 | G6 | In-tour checkpoint/resume (Q-21 = D48 D-6) | not for first stages / build now | not now; reconsider at ≥ 1 interruption per 10 solves | S2-S5 | no |

### Later (release, paper submission, G7)

| id | gate | question in plain words | options | recommendation | blocks what | DL row |
|---|---|---|---|---|---|---|
| R-81 | G7 | How the "Classical/RL ablations" item is met, given G3 closed neutral with no RL policy (G7-1) | amend the item to the P-168 R-3 screen + neutral result / train SAC on a pre-registered region / sign G7 CONDITIONAL | amend, unless a skill qualifies under R-3 before G7 | G7 checklist (a `VALIDATION_PLAN.md` change) | yes |
| R-82 | G7 | Which existing evidence counts for the ablation item (G7-2) | report A2-A7 as they are / re-run A3-A5 on fresh seeds | as they are; re-run only claims in the abstract if asked | report | no |
| R-83 | G7 | Release milestone before G7 (G7-3 = RELEASE_READINESS D8 tag name) | tag `v0.1.0` (G1/G2, "not a G7 pass") / `paper-g1g2-v1` / wait | `v0.1.0` once RELEASE_READINESS §4 is done | paper citation | yes |
| R-84 | G7 | Per-gate read-only verifiers (G7-4) | each scored gate adds `tools/verify_gN.py` / one at G7 | per gate | G4 report merge | no |
| R-85 | G7 | Clean-environment test (G7-5) | fresh distro/container `uv sync --locked` + verifiers / rely on CI | fresh environment, before the tag and at G7 | G7 item 2 | no |
| R-86 | G7 | Confidence method for ablations (G7-6) | Wilson per arm + exact McNemar for paired seeds / per ablation | the G3 design's method | any new ablation prereg | yes |
| R-87 | G7 | CPU throughput reporting (G7-7) | report the D48 D-1 probe / existing single-process numbers with the 3× disagreement | probe if G6 runs it anyway (R-22) | G7 item 4 | no |
| R-88 | G7 | Report form (G7-8) | technical report in `docs/` + paper / paper only | both | G7 item 6 | no |
| R-89 | G7 | Second-host bit identity (G7-9) | run one G2 self-check elsewhere / state single host | state single host unless a host exists | report §8 | no |
| R-90 | G7 / privacy | Repository visibility for the paper and release (RELEASE_READINESS D2): it is public today (`FACT`, RELEASE_READINESS §0) | keep public, tag the cited commit / separate slim release repository | keep public (D2); see R-24 for anonymity | release | yes |
| R-91 | G7 | Licence (RELEASE_READINESS D3) | keep Apache-2.0 (decided 2026-11-23); optionally declare it in `pyproject.toml` (G1-frozen) | keep; declaring needs an explicit OK | release | yes (if `pyproject.toml` changes) |
| R-92 | G7 | Records in the release (D4) | all (2.8 GB tree) / + slim archive asset (≈ 0.9 GB) / prune going forward | all for the tag, + slim archive if a DOI archive is wanted; no history rewrite | release | yes |
| R-93 | G7 | G2 artifact inputs (D5) | release-asset bundle (≈ 9 MB) / un-ignore paths / commit tables only | release-asset bundle | G2 artifact check on a clone | yes |
| R-94 | G7 | Accept the G1 frozen-path drift (`pyproject.toml`, `uv.lock`, `cube_solve/`) as additive (D6) | accept and record / re-check at `2708ba4` | accept and record | release, verify_g1 | yes |
| R-95 | G7 | Keep `CLAUDE.md` and AI-workflow files public (D7) | keep / remove going forward | keep | release | no |
| R-96 | G7 | `CITATION.cff` (D9) | adopt the draft at the root at tagging time / edit / skip | adopt after filling version and date | release | no |
| R-97 | paper | AI-use acknowledgment wording (IEEE: name the system, sections, level of use; the author must write it; TODO in `main.tex`) and the README's "independently reviewed" wording (RELEASE_READINESS §4 item 2) | – | author writes it; README states the reviewers were language-model instances | submission | no |
| R-98 | privacy | Moving sensitive material to a private repository: deferred by the user on 2026-12-19 (`PRIVACY_REDACTION_PLAN.md`). When to revisit | revisit at the release tag / at submission / never | revisit before the release tag (this register) | release | yes (when taken) |

---

## Not in this register

- Decisions already taken and recorded (P-192..P-200), listed only where a value is still to be recorded (R-20).
- Working steps with no choice in them (e.g. run `tools/test_run_logged.py` by hand, merge plan finding 4).
- G6 brief content: another worker is writing it; the G6 rows here are its source questions, not its answers.
