# Sceptical review of `PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md` (2026-12-19; UNSCORED; DRAFT)

**Seventh session:** status per finding (fixed in commit / decision G-x / open) in §4.

**Status: review of a draft that is NOT IN FORCE.** Written in the sixth D49 session as an outside reviewer would:
every number and file:line of the draft was checked against the outline, the decision brief, STATUS, the README,
D48, the G4 draft, VALIDATION_PLAN, DECISION_LOG (all read through git; nothing in the main tree was opened) and the
code. No simulation, compile or rendering was run. Labels: `FACT` (checked; source given), `INFERENCE`, `PROPOSAL`.

**Line numbers.** Draft lines are as at `a4a1ae8` (before the edits listed in §3). D49 code lines are as at the head
of this branch (D49 code is unchanged since `34f12a9` except `g6_compile.py` / `s1_compile.sh` / `c13_probe.sh`,
changed at `601e3d8` below the lines cited). G4 files (`criteria.py`, `integrity.py`, `run.py`, `verdict.py`) as at
`main` `da155ab`.

**Severity.** **High**: a failure could be counted as a success or drop out of the denominator, an integrity violation
could pass, or a post-hoc choice could go undetected. **Medium**: the draft promises a check the code does not make
(fails closed or is unlikely), or two texts contradict each other on a rule. **Low**: wording, references, figures.

## 1. Summary

| Severity | Count | Ids |
|---|---|---|
| High | 4 | R1-R4 |
| Medium | 12 | R5-R16 |
| Low | 16 | R17-R32 |

Checked and correct (`FACT`): all 23 draft-time SHA-256 prefixes of §2.1 (D49 files at `34f12a9`, frozen G4 inputs
at `da155ab`); every frozen-file line cited (`seq_tour.py:88/90/121/279`, `criteria.py:116/233-256/539-549/
1224-1225/1753`, `compile.py:71/137/650`, `run.py:202`); every D49 code line cited (`g6_pipeline.py:107/239`,
`stage_solve.py:79-106/90-96/104-106`, `recolour.py:41-63/52-57`, `g6_verdict.py:65-170/171/350/373`,
`g6_exec.py:24-27/81/82/89/93-95`, `g6_runner.py:61`, `stats.py:21/30/36`, `g6_compile.py:1-46/80`); README lines
93-94, 102-106, 222, 225-230, 228, 425-428, 453-457 (at `a4a1ae8`); outline lines 25-206, 229, 233, 249-253, 325-335,
355; D48 lines 20, 39, 78-81, 255, 258, 290; G4 draft lines 22-24, 172, 410-413, 415-436; VALIDATION_PLAN 94-102,
117 (every taxonomy label used exists); DECISION_LOG 290-292; `PHASE_6_G6_PLAN_DRAFT.md:45`. Statistics recomputed:
6/116 one-sided 95 % upper 9.95 %; 2/6 two-sided [4.3 %, 77.7 %]; all-clean lower bounds 5.0 / 54.9 / 80.7 / 95.0 %;
per-op 0.70 / 0.23 / 0.052 % at 98 ops; D10 rate → S ≈ 0.55 %; 30 / 100 stage-R solves 8.0 / 11.8 and 26.7 / 39.2
machine-days; draws 734000-739999 for seeds 34000-34999, r ≤ 5, no collision inside the block.

## 2. Findings

### High

**R1 — Run-level INVALID is promised but never computed.** Draft §5.4 (lines 290-293: "INVALID: any G4 §5.6 cause
(...), any H3 violation, any `PATHS_DISAGREE`, or a failed reproducibility re-run"), H3 (line 69: "a violation makes
the run INVALID"), §5.1 (line 263). `FACT` (code): `g6_exec.run_verdict` (`g6_exec.py:527-556`) collects only ledger
problems, ledger hashes, the STARTS chain and foreign files into `integrity_problems`; the aggregate status is only
`REPORTED` or `INCOMPLETE` (`g6_verdict.py:373`); a hidden-reset or `criteria.integrity` failure fails the solve only
(`g6_verdict.py:343`, reason `OTHER`). Not checked at verdict time, although G4's `integrity.py` checks each (§5.6):
manifest code hashes (`integrity.py:195` `code_problems`), artifact / plan / plan-spec SHA-256 (`:358`
`artifact_problems`), frozen paths vs the manifest commit and dirtiness, the registered trial list, record metadata vs
its manifest entry and start (`:376` `record_problems`), more than `MAX_STARTS` starts, array files listed, config and
`skipped_draws` vs the registered list, the stored-pass rule (`criteria.py:1862-1865`), the reproduced-read check
(`:539` `check_reproduced`, RERUN_REQUIRED). (Several are checked by `g6_exec` at a resume, not by the verdict.) This is
the same class of gap as G4 §3.3: the text describes a check as if it existed.
*Fix (`PROPOSAL`):* a G6 integrity step that returns INVALID / INCOMPLETE / none, reusing G4 `integrity.py` read-only
where the semantics match (it imports neither executor nor runner), with H3 violations and (if kept) `PATHS_DISAGREE`
as run-level causes; mutated-folder tests. Until then mark §5.4 "PROPOSAL; not implemented" (§10 to-do).

**R2 — A started trial without a record drops out of k/N.** H5 (line 71: "N = every started trial ... 0 dropped
trials"); §7.3 (lines 349-350: "still INCOMPLETE after that is reported INCOMPLETE"). `FACT`: `aggregate` sets
N = number of records present (`g6_verdict.py:368-369`); `run_verdict` marks a manifest trial without a record
`NOT_RUN` and leaves it out (`g6_exec.py:544-546`). A tour that dies with MemoryError / OSError leaves no record and is
re-run (`g6_exec.py` docstring, worker rules); if it never completes within `MAX_STARTS`, k/N is still printed over
the remaining trials. `INFERENCE`: the trials that crash repeatedly are likely the long / pathological ones, so the
reported rate is biased upward. G4 instead reports NOT PASSED once `MAX_STARTS` are used (`integrity.py` header).
*Fix:* register that, once the run ends (last start used, or a cap stop), every **started** trial without a record
counts as a failed solve in the headline k/N (reason `OTHER`, sub-label `no_record`), never-started trials after a
cap stop are listed separately (decision G-27, brief §6), and `aggregate` gets the started set from STARTS / the ledger, not from the records.

**R3 — The verdict does not bind a record to its manifest trial (seed, hold, plan).** `FACT`: `g6_verdict.py` never
reads the record's executor `seed`, `hold` or plan SHA-256 (no occurrence in the file); `g6_tour` compares only the
`g6` block (scramble, draw, solution) with the manifest trial (`g6_verdict.py:258-261`, `:271-272`). G4 does both
(`integrity.py:376` `record_problems`, `:252` `binding_problems`: tour-written ops and plan vs the hashed plan).
`INFERENCE`: a tour executed with another seed (different noise streams), another hold or another plan file, written
with a consistent `g6` block, would be judged as the registered trial — a seed-substitution / re-run hole.
*Fix:* record `seed` = trial seed, `hold` = trial hold, plan SHA-256 = manifest, executed op list = hashed plan ops,
each a run-level integrity cause (R1).

**R4 — "Skipped draw → r + 1" is free input; nothing checks it.** Draft §3.3 items 3-5 (lines 179-188: "a compile or
gate failure is listed in `skipped_draws` ... so plan selection depends on compile outcome only through this listed
rule"). `FACT`: `skipped_draws` is copied from the trial file into the manifest (`g6_exec.py:155-156`, `:209`) and
into the aggregate (`:554`); no code checks that a trial with r > 0 has every r' < r listed, that each listed draw
really failed (planner failure, compile summary `fail`, or a failed G6 gate), or that no listed draw compiled cleanly;
there is no G6 trial-list builder (G4 has `scored_list.py` with a manifest-derived D6 count). `INFERENCE`: a draw whose
plan compiled but looked hard could be listed as "skipped" and replaced — the post-hoc selection the rule exists to
prevent — and the 5 % stop rule (§3.3 item 5) has no computed input.
*Fix:* a list builder that attempts draws in r order and records each draw's planner result, compile-summary hash and
gate result; the validator and the verdict check the chain (every r' < r listed with a failing, hashed compile or
planner result; skipped share ≤ ⟦PH-13⟧) as integrity causes.

### Medium

**R5 — `PATHS_DISAGREE`: solve FAIL or run INVALID?** §3.5 (line 214: "fails the solve (`g6_verdict.py:350`)") vs §5.4
(line 293: INVALID). Code and outline line 87: fails the solve. Decision G-26 (brief §6); the draft must say one.

**R6 — H4 "every PASS colour-solved by all three paths" is not what decides a PASS.** Lines 70, 261. `FACT`: a PASS
needs the cubie and geometric checks in `g6_tour` (`g6_verdict.py:291-309`); the facelet path can only fail a solve
through `PATHS_DISAGREE` (`:350`). A colour status `NOT_CHECKABLE` (e.g. an exception in the facelet path, caught in
`colour_block`, `:329-331`) does not fail the solve; `aggregate` lists such solves as `pass_but_not_colour_solved`
(`:399`) but counts them in k. `INFERENCE`: unlikely (the facelet path raises only on a malformed string), but it is a
path by which an unverified solve counts as success. *Fix:* PASS requires colour status `COLOUR_SOLVED`; one test.

**R7 — Hold-by-seed-parity (§3.2, line 167) is not enforced.** `FACT`: `validate_trials` checks only
`hold ∈ R4.HOLDS` (`g6_runner.py:158-159`); the verdict never reads the hold (R3). A trial list could assign holds
after seeing plans. *Fix:* validator and verdict check hold = parity rule(seed).

**R8 — "Independent analysis, as G4 §7.5" overstates.** §7.5 (lines 361-365). `FACT`: the G6 verdict's bookkeeping
checks call the G4 **runner's** helpers (`R4.ledger_problems`, `starts_chain_problems`, `foreign_files`;
`g6_exec.py:536-538`), whereas G4's `integrity.py` deliberately imports neither executor nor runner (`integrity.py:1-5`).
*Fix:* say so, or build the G6 step on `integrity.py` (R1); keep PH-22 open.

**R9 — "Every verdict run kept in exclusive-create mode" (§7.4, lines 356-357) is not implemented.** `FACT`:
`g6_exec.py verdict` prints JSON only (`main`, `g6_exec.py:652-655`); no `keep_verdict_run`, no `check_reproduced`.
*Fix:* implement (G4 `integrity.py:539`, `:553`) or mark as a §10 to-do.

**R10 — The reproducibility re-run (§7.6, lines 369-371) has no code.** G4 has `verdict.py`'s selfcheck folder and
log; G6 has nothing comparable. Add to §10.

**R11 — Discretionary branch after registered data.** §4 line 251: "R starts only if ⟦PH-18: block S complete, or
user decision⟧". A user decision taken after stage-S results are seen is a post-hoc choice. *Fix:* register the rule
(e.g. R runs once S is complete, whatever its k); any other choice is a deviation (§7.9).

**R12 — Non-reproducible solutions allow spec regeneration.** §0 item 6 (lines 47-48), §3.3 item 2 (lines 174-176):
13/40 random-state solutions involved a time-out, so regenerating a spec can yield another solution and plan, and
nothing records how many times a draw's spec was generated. *Fix:* each spec generated once by a logged command at a
recorded commit, spec hashes committed before any compile; a regenerated spec is a listed deviation.

**R13 — G6 item 4 sign-off without a stated minimum.** §5.4 lines 296-297 ("the user's sign-off decision on the
reported result"), §1.2 line 85. *Fix:* state before the run whether stage S counts as "nontrivial" (PH-1) and that
G6 item 4 is not met if H1 fails for every stage so designated; stage S alone never meets item 5.

**R14 — Registering the G6 block would make the runner refuse its own trials.** §3.4 / §10 item 6 (adopt
`seed_audit.REGISTRY`, commit the snapshot). `FACT`: every registry row, approved-unused included, is a "used" range
for draws (`g6_pipeline.py:53-58`), and a collision refuses a scored trial (`g6_runner.py:173-174`). *Fix (freeze
to-do):* exempt the G6 block's own rows for the G6 trial list, with a test.

**R15 — S1 pass line does not fit the prepared S1.** §10 item 2 (line 446) cited outline line 355 ("≥ 4/5 stage-R plans
compile, else RCA"); the prepared S1 (`s1_compile.sh`, STATUS) compiles 10 **stage-S** specs. No pass / RCA rule exists
for them — decision G-25 (brief §6). Reference corrected (§3, E9).

**R16 — Compute used is a lower bound.** §6.3 line 324, H6 line 72. `FACT`: used compute = summed `wall_s` of the
run's records (`g6_exec.py:24-25`, "a lower bound"); tours lost to interruptions are not counted, so the cap and H6 can
be exceeded unseen. *Fix:* add interrupted-tour wall time (from STARTS / `_interrupted/` timestamps) or disclose it in
H6.

### Low

**R17** — Line-reference base (lines 25-26) said every line is at `34f12a9`; README lines are at `a4a1ae8` (shifted by
29). **Fixed** (E1).
**R18** — §1.2 item 5 (line 86): "≈ 27 machine-days at c = 1 busy"; 27 is the quiet figure, busy ≈ 39 (§6.2 line 313;
100 × 9.4 h = 39.2 d). **Fixed** (E2).
**R19** — §6.3 (line 328): "0.75-1.03 GiB" from README line 457's 754-1,034 **MiB** (= 0.74-1.01 GiB). Same slip in
the decision brief line 112. **Fixed** (E7, E11).
**R20** — §7.6 (line 371): "≈ 2 × 6.4-9.4 h" for a re-run of one stage-S and one stage-R trial; ≈ 3.0-5.1 h +
6.4-9.4 h. **Fixed** (E8).
**R21** — §2.1 (line 116): `CODE_FILES` covers 12 of the 15 D49 files listed, not `g6_compile.py`, `s1_compile.sh`,
`run_logged.sh`. **Fixed** (E3).
**R22** — §5.3 (line 274): `criteria.py:233-256` is the table only; the first-failing rule is `:1795-1815`. **Fixed**
(E4).
**R23** — §3.4 (line 201): "Never used: 28151-28199 ..." reads as "these were never used" (28151-28160 are PR2's).
**Fixed** (E5).
**R24** — §5.4 (line 294): INCOMPLETE "after the last allowed start" is not what `g6_verdict.py:373` does (count
comparison only). **Fixed** wording (E6); rule itself → R2.
**R25** — Statistics wording §6.1 (lines 303-306): a two-sided 95 % interval and a one-sided 95 % lower bound are both
reported; the latter is the 90 % two-sided lower limit. Register which is the headline, so it is not chosen later.
**R26** — §3.4 (lines 194-195) "every number is checked against both columns": the runner checks draws against every
registry row, trial seeds only against `config.seed_ranges` (`g6_runner.py:162-163`); seeds rely on the freeze-time
`seed_audit.py check`. Clarify, or add the seed check.
**R27** — Interruption as a selection device: an operator stop during a failing tour and its re-run are disclosed only
by STARTS / `start_k`. With deterministic physics the re-run should repeat the outcome; report per re-run trial the
`_interrupted/` evidence and whether the re-run matched it where comparable.
**R28** — Verdict robustness: for `uniform_state` the verdict re-derives X through `make_scramble`, which runs the
solver for a move sequence (`g6_pipeline.py:122-125`, 30 s); its `RuntimeError` is not caught (`g6_verdict.py:251-257`),
so a time-out crashes the verdict (fails closed). Compare `uniform_random_state(draw)` directly.
**R29** — Limitations (§12) should state that k/N is conditional on plannable and compilable draws (planner / compile
failures are outside N).
**R30** — Solution choice wording: the draft (§3.3 item 2) says "first solution meeting the target" (= code, minimise
off); outline Q-2 and brief G-3 say "shortest under the stage policy". They differ for stage R. Align when G-3 (PH-2)
is decided (not changed here: it is a proposal's wording).
**R31** — Outline H6 (line 56) says the cap stops the run "as G4 NR1 (P-192)", but `g6_exec.py:25-26` and outline Q-17
say G4 only logs and the G6 self-stop is new; outline H3/H4 (lines 53-54) say "voids the run" / "both models" where the
draft says INVALID / three paths. Consistency only (outline not edited).
**R32** — The §2.1 draft-time hashes of `g6_compile.py` and `s1_compile.sh` no longer match the branch head (changed at
`601e3d8`, launcher git-check fix); expected ("they will change").

## 3. Edits applied (errors of fact or reference only; no decision changed)

| # | File | Edit | Finding |
|---|---|---|---|
| E1 | draft lines 25-26 | line-number base: code at `34f12a9` (unchanged at `a4a1ae8`), README at `a4a1ae8`, G4 at `da155ab` | R17 |
| E2 | draft §1.2 item 5 | "≈ 27 machine-days at c = 1 busy" → "≈ 27 (quiet) / 39 (busy) machine-days at c = 1" | R18 |
| E3 | draft §2.1 | `CODE_FILES` covers 12 of the 15 D49 files; the three not covered named | R21 |
| E4 | draft §5.3 | citation `criteria.py:233-256` table + `:1795-1815` rule | R22 |
| E5 | draft §3.4 | "Never used" → "Never to be used by G6 (used or reserved elsewhere)" | R23 |
| E6 | draft §5.4 | INCOMPLETE described as the code does it (count comparison), pointer to R2 | R24 |
| E7 | draft §6.3 | stage-S peak RSS "754-1,034 MiB = 0.74-1.01 GiB" | R19 |
| E8 | draft §7.6 | re-run cost "≈ 3.0-5.1 h + 6.4-9.4 h" | R20 |
| E9 | draft §10 item 2 | outline line 355's rule is for stage-R plans; no pass line yet for the 10 stage-S specs | R15 |
| E10 | draft §11 | item 7 pointing to this review | — |
| E11 | `G6_DECISION_BRIEF_DRAFT.md` §4 | peak memory "754-1,034 MiB (0.74-1.01 GiB)" | R19 |

Not applied (decisions or code changes for the user): R1-R16, R25-R31. The test `test_d49_prereg_draft.py` still
passes (wording verbatim, every placeholder listed).

## 4. Status per finding (seventh session, 2026-12-19; `FACT` unless labelled)

Fixed = the code or text now does what the finding asked, with tests (commit on `g6-offline-tools`). Decision =
left to the user under the G-id named (brief §2, §6); where the fix embodies that decision, the code implements the
**strictest** option as a named constant and the brief states the code behaviour. Open = neither.

| Id | Sev. | Status | Where / what |
|---|---|---|---|
| R1 | High | **fixed** in `d0553b2` | `g6_integrity.py`: run-level INVALID / RERUN_REQUIRED / INCOMPLETE from every G4 §5.6 cause that applies (mapping in README §19.1), H3 violations, `PATHS_DISAGREE`; `run_verdict` reports no rate for an INVALID run; 24 mutated-folder tests (`test_d49_integrity.py`) |
| R2 | High | **fixed** in `f5f94b9`; rule = decision G-27 | runner writes hash-chained `BEGUN.txt`; NO_RECORD / NOT_STARTED reported separately; strict defaults `NO_RECORD_RULE = "count_as_failure"`, `NEVER_STARTED_AT_END_RULE = "count_as_failure"` (`g6_verdict.py`); 7 tests |
| R3 | High | **fixed** in `66895f5` | `g6_integrity.binding_problems`: tour seed / hold required and equal, fault None, executed ops = hashed plan ops, plan path, g6 block fields, metadata plan SHA-256; 11 tests |
| R4 | High | **fixed** in `646497e`; values = decision G-8 | `g6_draws.py`: skipped draws checked against hashed compile summaries / plan specs (permitted reasons only, chain r' < r complete, no clean compile listed, no draw compiled twice, every trial draw compiled cleanly once, r ≤ `MAX_R`, stop fraction); runner refuses, verdict INVALID; strict default: compile harness exception not a permitted reason; 15 tests |
| R5 | Med | **fixed** in `d0553b2` (code) / `342f88e` (draft text); decision G-26 open | one behaviour: `PATHS_DISAGREE_RULE = "invalid_run"` — the solve fails and the run is INVALID; draft §3.5 / §5.4 say so |
| R6 | Med | **fixed** in `f2ef501` | `evaluate_solve`: a PASS needs recolouring status `COLOUR_SOLVED`; test |
| R7 | Med | **fixed** in `f2ef501` | hold = seed parity: `validate_trials` problem (scored) / warning (smoke); `g6_integrity` INVALID cause (scored); tests |
| R8 | Med | **fixed** in `d0553b2`; G-22 stays open | the verdict's integrity step imports neither runner nor executor and reuses G4 `integrity.py` read-only (static-import test); draft §7.5 corrected |
| R9 | Med | **fixed** in `d0553b2` / `f2ef501` | `check_reproduced` (RERUN_REQUIRED) in `d0553b2`; `verdict --keep` keeps every run in exclusive-create mode (G4 `keep_verdict_run`) in `f2ef501` |
| R10 | Med | **fixed** in code (ninth session, `g6_rerun.py`, README §21.1); decision G-24 (subset rule, severity) open | re-run of a fixed, outcome-blind subset (`sha256_rank_per_stage`, 1 per stage) into a separate folder, compared field by field and array by array with no tolerance; NOT_REPRODUCED -> combined RERUN_REQUIRED; until a REPRODUCED comparison is combined the verdict keeps R10 in `unresolved`. (The independent re-scorer, `d0fbfd6`, G-22, re-scores the same records; it is not this.) |
| R11 | Med | decision G-15 | register "R runs once S is complete, whatever its k" or another rule before the freeze |
| R12 | Med | decision G-4 + freeze to-do | spec generated once by a logged command, hashes committed before compile; `g6_draws` now refuses a draw compiled in two summaries (compile side only) |
| R13 | Med | decision G-2 | what counts as "nontrivial" for G6 item 4 |
| R14 | Med | open (freeze to-do under G-7) | exempt the G6 block's own registry rows for the G6 trial list |
| R15 | Med | **strict default** in `f2ef501`; decision G-25 open | `g6_compile.S1_PASS_RULE = "all"`; `s1_reading` in every summary: PASS only if every plan compiles and passes the gate, else RCA |
| R16 | Med | decision G-11 (disclosed) | compute used stays a lower bound; `BEGUN.txt` now counts the attempts that left no record (per trial `attempts`) |
| R17-R24 | Low | fixed (sixth session, E1-E8) | — |
| R25 | Low | decision G-5 | headline interval |
| R26 | Low | open (wording) | seeds checked against `config.seed_ranges` only; freeze-time `seed_audit.py check` |
| R27 | Low | partly (`f5f94b9`) | `attempts` per trial reported; comparison with `_interrupted/` evidence not built |
| R28 | Low | **fixed** in `f2ef501` | `g6_tour` catches the solver time-out (RuntimeError) as a solve failure; test |
| R29 | Low | open (wording) | limitation "k/N conditional on plannable and compilable draws" (draft §12 now says it, `342f88e`) |
| R30 | Low | decision G-3 | solution choice wording |
| R31 | Low | open | outline wording (outline not edited) |
| R32 | Low | expected | hashes change until the freeze |

## 5. Coordinator and re-scorer findings (eighth session, 2026-12-19; `FACT` unless labelled)

| Id | Sev. | Status | Finding / fix |
|---|---|---|---|
| C-1 | Med | **fixed** in `b37cf4a` (failing-first test `test_aggregate_refuses_a_denominator_that_does_not_cover_the_registered_list`) | `g6_verdict.aggregate()` built N from `len(results) + len(counted)` and used `n_registered` only for the INCOMPLETE status, so a caller passing `run_ended=True` with an incomplete `never_started` list would have shrunk N silently (`g6_exec.run_verdict` derives both lists from the manifest, and integrity checks manifest = registered list, so the existing path was sound). Now, with `n_registered` given, `len(results) + len(no_record) + len(never_started)` must equal it and the two lists must be disjoint and duplicate-free; otherwise the aggregate is **INVALID** with `denominator_problems` and no rate (fail closed, not an exception). The independent re-scorer (`g6_rescore.py`, G-22) derives its denominator from the registered trials file itself, never from the primary's lists |
| RS-1 | Med | **fixed** in `d0fbfd6` (failing-first test in `test_d49_integrity.py`) | found by the independent re-scorer on its first comparison: `g6_integrity.binding_problems` bound only the scramble cubie to the manifest trial (docstring: "scramble"), so a record whose `g6.scramble.moves` differed from the registered moves failed as a solve instead of making the run INVALID; every registered scramble field is now bound |
