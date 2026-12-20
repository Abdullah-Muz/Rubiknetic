# verify_g4 fixes before the PR2 re-judge (branch `g7-verify-fixes`)

2026-12-20. Branch `g7-verify-fixes` from `g7-repro-guide` `58a70de`. Labels: `FACT` (reproduced here),
`INFERENCE`, `PROPOSAL`. No simulation, no MuJoCo, no frozen file edited, `pilot_r2/` and every round-2 record not
read (the throwaway clone never checked it out: sparse-checkout excluded it, and `rm -rf` plus an absence check ran
before every step).

## 1. What the after-pilot script compares on the pre-freeze path (item 1)

`FACT` (`tools/post_pr2.sh` on `g4-postpilot-prep` `3c04385`, lines 14-18, 129-131, 228-360):

- The `rejudge` step (A3b) runs **before** the freeze. The tree is `main` + merge 1 (`g4-launcher-fix`,
  `g4-pr2-report`, the P-200 (4) commit, `g7-repro-guide`; merge plan 9.6 step 2b). None of these touches
  `experiments/E9_scored_g4/criteria.py` (`git diff main...<branch>`: empty), and `g4-freeze-prep` and patches 01-09
  come later (merge 2, `freeze` step). So the two scorers are **main's `criteria.py`** (pre-RM-2: no
  `CRITERION_ORDER`, no stop-reason rule) and **`tools/verify_g4.py` as merged at step 2b**.
- It runs `tools/g4_criteria_dump.py` (criteria.py's `pass`, `failures`, `first_failing_criterion`,
  `failure_reason` per tour) and then `tools/verify_g4.py --results … --trials … --compare <dump> --skip-git-check
  --full`.
- Status `AGREE` only if all hold, otherwise STOP (exit 10):
  1. `verify_g4.py` exits 0. Exit 1 comes from any run-level INVALID cause or **any per-tour difference in
     `verify_g4.compare(…, detailed=True)`**: `pass`, `reason`, `first failing criterion`, and the **set of failing
     criterion ids** (criteria.py's ids normalised `"5.5 S6 / x"` → `"5.5 S6"`).
  2. The comparison line says n of n tours agree, n = number of tours in the dump / D36 report.
  3. Each tour's PASS/FAIL parsed from `verify_g4.py`'s per-tour line equals the dump's `pass`, and the dump's `pass`
     equals the D36 report's `pass_`.

So on the pre-freeze path, **reason, first failing criterion and id set all count**, not only pass/fail.

### Can F1, F2, F3 stop it on real round-2 records?

- **F1 — yes, possible.** `verify_g4` (58a70de) maps "5.4 missed-detections" to `UNMAPPED`; main's criteria.py maps
  it to `OTHER`. On the pre-freeze path the reason is that of the first failing criterion, so a PR2 tour whose first
  failing criterion is "5.4 missed-detections" gives a reason DISAGREE → exit 1 → STOP. That happens for a tour that
  completed all its operations without a SAFE_STOP (a stopped tour fails "5.1 ops-recorded" first, `OTHER` on both
  sides) and has no 5.1-5.3 failure. `INFERENCE` from `seq_tour.py` (main, lines 1139-1158): `missed_detections`
  gets a turn whose own `ok_oracle` / `ok_all` audit flags failed, or a carry whose `carry_audit` failed, with no rule
  firing. Any audit flag that §5.2 / §5.3 do not judge with the same limits (e.g. a flag on a field §5.2 does not
  judge, or a carry audit limit below §5.3's) leaves "5.4 missed-detections" as the first failing id. Given the
  `FACT` that a PR2 tour failed with a missed-detection criterion, F1 had to be fixed before the re-judge.
- **F2 — no.** criteria.py's extra "5.1 ops-recorded" failure ("ops_completed != stopped op") appears only in a
  stopped tour, which already fails "5.1 ops-recorded" on both sides (the SAFE_STOP itself). Pre-freeze there is no
  stop-reason rule, so first failing criterion (`5.1 ops-recorded`), reason (`OTHER`) and id set are equal. It
  matters only after patches 06/09, whose rule skips the SAFE_STOP's own 5.1 failure. Besides, `seq_tour.py` writes
  `safe_stop.op = i_op` with `ops_completed = n_ops_done`, equal at a stop by construction.
- **F3 — no for PR2.** It concerns fault tours only. `INFERENCE` from main's README (lines 184-188) and the PREREG
  candidate (§3.4, line 260 ff.): PR2 is ten unscored tours on random six-move sequences (seeds 28151-28160 + top-up),
  no fault; the D-3 fault smoke tours run after PR2 (P-199 (3)) and are not in the re-judge.

### Further pre-freeze STOP risks found (not F1-F3)

The record-level comparison (section 3) found more ways the pre-freeze path can STOP on clean tours:

- **Within-section order.** Main's `criteria.first_failing_criterion` takes, inside the first failing section, the
  first id of its own failure list (per turn, earliest turn first; inside a turn "5.2 state" comes last). Appendix A
  and `verify_g4` use the §5.x text order (patch 05 / RM-2 brings criteria.py to it at the freeze). An unstopped tour
  with two different ids in its first failing section (e.g. "5.2 core-slip" on turn 1 and "5.2 turn-error" on turn 3,
  or "5.2 state" with any other 5.2 id) gave a first-failing and usually a reason DISAGREE.
- **Id names.** criteria.py emits "5.1 magnet-validity" (tilt, near-perpendicular) and "5.1 start-contacts" (start
  contacts, start cubie penetration); `verify_g4` put them under "5.1 magnets" / "5.1 pre-t0": an id-set DISAGREE and
  a first-failing DISAGREE.
- **Drive impulse on a jam-stopped turn.** criteria.py (as G2's `E8_scored_g2/analyze.py:107`) does not judge the
  drive-impulse sign when `jam_stop` fired; `verify_g4` did. A jam-stopped clean tour whose jammed turn recorded a
  drive impulse ≤ 0 gave an id-set DISAGREE.

## 2. What changed (`tools/verify_g4.py`, `tests/test_verify_g4.py`; commit `bb87c1f`)

Each change is from the pre-registration text (main `PREREG_REV3_CANDIDATE.md`, §4, §4.1, §5.1, §5.2, Appendix A)
or, where the text says "as G2", G2's registered rule. No criteria.py code was copied or imported; `verify_g4.py`
still imports only `verify_g1` and `rubiknetic.cube_logic` (test `test_tool_imports_no_judging_code`). Tests were
written first and failed before the change (`FACT`: 6 of 8 F1-F3 tests failed on 58a70de; the two that passed are
the guard cases `A7d: drop suspected` / `jam_stop`; then the ids, comparison and drive tests: 9 of 9 failed before
their change; 17 new tests in all).

| Item | Change | Text basis |
|---|---|---|
| F1 | `REASON_ROWS`: own row `5\.4 missed-detections` → `OTHER` (inserted after the `5.1` rows, so patch 06's context is untouched); a test asserts no id in `CRITERIA_ORDER` is `UNMAPPED` | Appendix A names no row for it; §7.1's taxonomy keeps `OTHER` for the rest; since P-195 `missed_detections` holds silent-rule carry audits, category `OTHER` by P-197 (2). (The Appendix A table should name it: `PROPOSAL`, a PREREG text edit for the user.) |
| F2 | `check_ops_recorded`: in every tour kind with a SAFE_STOP, `ops_completed != safe_stop.op` is its own "5.1 ops-recorded" failure ("ops_completed X != stopped op Y: …"), not a message starting with "SAFE_STOP " (so patch 06's stop rule keeps it among the remaining failures, as criteria.py) | §5.1 "the record shows an online stop": the completed operations end at the stopped op |
| F3 (a) | Fault tours: a stop at the fault op of a TF2-TF5 tour is allowed under "5.1 ops-recorded" whatever its rule; any other stop (other op, TF1, unknown fault) fails it. Which rule stopped the tour stays S1's question | §5.1 "an online stop that the fault rules allow"; §4.1: an "A2/I1 failed (A empty)" stop "fails S1 of every fault", while the carry stops, "never a fault op", "fail 5.1 ops-recorded and S1" |
| F3 (b) | "5.5 fault-definition" fails if the record's `fault.op_kind` is absent or not the fault's registered kind (before: absent accepted) | §4 / §5.5 fault definition; record format `fault {id, op, op_kind}`; an absent field is NOT_CHECKABLE, which fails, as everywhere in this tool |
| ids | "5.1 magnet-validity" (tilt ≤ 5°, no near-perpendicular pair) and "5.1 start-contacts" (start contacts zero, start cubie penetration ≤ 0.5 mm), in patch 05's `CRITERION_ORDER` positions | §5.1: the magnets bullet's pair-geometry clause; "the start contacts and pre-t0 checks pass" names the start contacts apart |
| drive | drive-impulse sign not judged on a turn whose `jam_stop` fired (the jam fails 5.2 guard in a clean tour) | §5.2 table "Causality; drive impulse sign: as G2"; G2's verdict rule `E8_scored_g2/analyze.py:107` |
| compare | (1) criteria.py's first failing "5.5 S6 / x" equals this tool's "5.5 S6". (2) `criteria_order_rule(repo)` reads the compared criteria.py **as text**: no `CRITERION_ORDER` assignment → `list` (pre-RM-2). Then a first failing criterion that differs from this tool's **only** by the within-section order is accepted (same section; criteria.py's id is the first of that section in its own failure list; this tool fails that id too), printed as `  note: <tid>: within-section order: …`, and its reason is checked through **this tool's** Appendix A rows. Pass and id set are still compared strictly. With patch 05 applied the rule reads `text` and the comparison is strict again | Appendix A `FACT` paragraph and patch 05's PREREG note: before RM-2 the code took the first id of the record's failure list within a section |

Output: one new line `criteria.py within-section order (read as text): list|text …` before the comparison line, and
`  note: …` lines after it (`post_pr2.sh` lists `  note: ` lines as report-only). The per-tour line, the comparison
line, the `DISAGREE` lines and the exit codes keep their format, so `post_pr2.sh`'s parser is unchanged.

Not re-implemented (stated in the output): the R2 / jam_stop decisions against their recorded raw values (§8).
criteria.py checks them; if it ever flags one on a real record, the re-judge shows an id-set DISAGREE (`8
thresholds`), which is a finding for the user, not a tool artefact.

## 3. Comparison results (pre-freeze: main `cdd4698` criteria.py vs this branch)

Harness: `tools/verify_g4_compare/` (`prop.py`, `listprop.py`, `filter.py`, `common.py`; a comparison harness, not a
judge: it imports both scorers in one process, which `verify_g4.py` itself never does). Throwaway WSL-git clone of
`main` `cdd4698` without `pilot_r2/`; WSL venv, `-B`, `OMP_NUM_THREADS=1`, one process at a time, ≥ 5 GB available
checked before each run. Both scorers see the same in-memory record; the comparison is `verify_g4.compare(…,
detailed=True, order_rule)` exactly as `--compare` runs it (pass, reason, first failing criterion, id set).

### 3.1 Record level: 7,220 synthetic records (`FACT`)

Bases: the six D10 records on `main` (2 pass, 4 stopped clean tours) and two D46 records with D42/C2c fields
(`D46_c2c_check/regress/tour_29899_c1.json`, `s28148/tour_28148_straddle.json`). Variants: the stopped records with
15 stop reasons (the 8 registered, combinations, unregistered, empty) × registered / other state label ×
`ops_completed` − 1 / = / + 1 × with / without a missed detection; a missed detection on every base; every base made
TF1-TF5 at the D7 op and at the stop op, with the 15 reasons; 41 single tampers (each §5.1-§5.4 criterion and §8) on
every base; all 780 tamper pairs on the passing bases; 2,000 random 1-4-tamper combinations (some with a stop reason
or a fault). Records with a disagreement on any compared field:

| Group | before (58a70de) | after (`bb87c1f`) | pass/fail | first failing (before → after) | reason (before → after) |
|---|---|---|---|---|---|
| clean tours | 1,534 | 917 | 0 → 0 | 709 → 82 | 271 → 82 |
| clean, `ops_completed` ≠ stop op (F2 shape) | 166 | 166 | 0 → 0 | 0 → 0 | 0 → 0 |
| clean, stop label not the registered one | 312 | 312 | 0 → 0 | 0 → 0 | 0 → 0 |
| fault tours (not in PR2) | 1,395 | 1,328 | 0 → 0 | 190 → 10 | 64 → 10 |
| all (7,220) | 3,407 | 2,723 | **0 → 0** | **899 → 92** | 335 → 92 |

156 records agree only through the within-section order rule (noted). The 21 F1 cases (`UNMAPPED` vs `OTHER`) are
gone; so are all `magnet-validity`, `start-contacts`, within-section and drive/jam cases.

Remaining clean-tour disagreements, by cause (none reachable, `INFERENCE`, from a record that `seq_tour.py` writes
from a real run; each would still be a STOP, and should be one, if it appeared):
- **"5.2 fields"** (82 first failing / reason, 209+ id set): the synthetic record lacks a required numeric turn field
  (`turn_error_deg` deleted). criteria.py names that "5.2 fields"; this tool fails the criterion whose field is
  missing (NOT_CHECKABLE). The PREREG text gives no id for an absent turn field (§5.1: "An absent field is
  NOT_CHECKABLE and fails the record"), so it was not copied. `seq_tour.py` writes every such field (all eight bases
  have them).
- **"8 thresholds" only in criteria.py** (~420): R2 or `jam_stop` set as fired in a turn log without the raw values
  behind it; criteria.py checks those decisions against `apB` / `tau_z` / lag, this tool does not (stated in its
  output). A real decision comes with its values.
- **"8 thresholds" only here** (148): (a) the mutation changed `safe_stop.state` but not the record's `state_label`
  (this tool checks they agree); (b) an unregistered stop reason (`jam`, `something new`, empty) in a clean tour,
  which this tool fails under §8 ("SAFE_STOP labels") and criteria.py does not. `seq_tour.py` writes only registered
  reasons and both fields from one value.
- **"5.4 final-state" only in criteria.py** (89): the record's `moves` changed away from the registered sequence;
  this tool reports that as a run-level INVALID cause ("record moves != registered sequence").
- **F2-shape and label groups** (478): `ops_completed` = stop op + 1 makes criteria.py judge one more handoff pose;
  a state label other than the registered one is a §8 failure here only. `seq_tour.py` writes `ops_completed` = the
  stop op and the registered label.

Fault tours (TF1-TF5; PR2 has none): 10 first failing / reason (6 "5.2 fields"; 4 "5.5 S1" here vs "5.3 retries" in
criteria.py for a synthetic retry added before a TF4 fault op) and id-set differences in S2 / S5 /
fault-definition on records made from stopped clean tours (a stop at a non-fault op, a SAFE_STOP in a TF1 tour,
etc.). Not needed for PR2; they belong to the D-3 fault smoke tours' re-judge, if one is run.

### 3.2 List level: hand-built failure lists (`FACT`)

As the review's check 11, but on the pre-freeze criteria.py: every single id, every ordered pair of ids, and 20,000
random 1-6-id lists in random order (40 % with the stop's own `[5.1 ops-recorded] SAFE_STOP {…}`, `[5.4
ops-completed]`, `[5.4 safe-stop]` strings, 10 stop reasons), fed to `criteria.first_failing_criterion` /
`failure_reason` and to this tool's `failure_reason` + `compare`:

| | before (58a70de) | after |
|---|---|---|
| clean-tour lists agreeing (pass, reason, first failing, id set) | 16,563 / 21,764 | **21,936 / 21,936** (5,941 via the within-section note) |
| TF1 lists with "5.5 S6 / x" re-statements | 1,857 / 5,000 | 4,460 / 5,000 |

The 540 remaining TF1 lists are a reason difference only: criteria.py maps "5.5 S6 / 5.3 contacts" to
`ROBOT_COLLISION` and "5.5 S6 / 5.x penetration" to `CUBIE_PENETRATION` (Appendix A "any contacts", "any
penetration"); this tool records an S6 failure as "5.5 S6" → `OTHER`. TF1 only; not in PR2. `PROPOSAL`: fix with the
fault-tour items above before a fault-tour re-judge.

### 3.3 The re-judge itself on the D10 records (`FACT`)

`tools/g4_criteria_dump.py` then `tools/verify_g4.py --results … --trials … --compare <dump> --skip-git-check --full`,
as `post_pr2.sh` runs them, in the clone:
- **pre-freeze tree** (`main` + `g4-launcher-fix` + `g4-pr2-report` + the P-200 (4) patch + `g7-verify-fixes`):
  order rule `list`; "6 of 6 tours agree (pass, reason, first failing criterion, criterion-id set)"; exit 0;
  `G4 re-judge: OK`.
- **post-freeze tree** (the rest of merge plan 9.6 + patches 01-09 as they are): order rule `text`; 6 of 6 agree;
  exit 0; the stopped tours' reasons are 06/09's (`ROBOT_COLLISION`, `HANDOFF_FAILURE` ×3).

Tests: `tests/test_verify_g4.py` + `tests/test_verify_g3.py` 99 passed on the branch (76 + 23; 17 new); 102 passed on
the post-freeze tree (06/09's tests included).

### 3.4 The same 7,220 records on the post-freeze tree (`FACT`; for the record, not needed for the PR2 re-judge)

criteria.py and `verify_g4.py` both with patches 01-09 (06/09's stop-reason rule included): pass/fail 0; F2-shape
group (166) **0 reason and 0 first-failing differences** (the review's F2 reason mismatch is gone); clean tours 70
first failing / 81 reason differences, every one a record with a deleted turn field ("5.2 fields", which 05 ranks
after "5.2 guard"); fault tours 42 first failing (32: a synthetic fault op that is not the D7 op, which this tool
fails under "5.5 fault-definition" and criteria.py only reports; 4 the TF4 retry case; the rest "5.2 fields"). A
registered trial list has D7 fault ops by §3.4 rule R6.

## 4. Patches 06 and 09

`FACT`: no variant needed. In a throwaway WSL-git clone (`--shared`, push URL `DISABLED`, `gc.auto 0`, `pilot_r2/`
excluded by sparse-checkout and removed and checked absent before each step): `main` `cdd4698` + `g4-launcher-fix`
`f8510f7` + `g4-pr2-report` `3399496` + the P-200 (4) patch + **`g7-verify-fixes` `bb87c1f`** + `g4-freeze-prep`
`0f0258a` + `g4-d45-inject` `d086e72` + `g4-tour-gif` `a8fc89c` + `g4-postpilot-prep` `3c04385`, then the series
01-09 from `g4-postpilot-prep`, unchanged: **every patch passes `git apply --check --cached` and applies** (index
only, so no `pilot_r2/` file is written). The same with `g7-repro-guide` in place of `g7-verify-fixes` also applies
(baseline). The F1 row was inserted after the `5.1` rows and the new tests before the D10 section so that 06's
`REASON_ROWS` and end-of-file test hunks keep their context; the `compare` change leaves 06's lines untouched. So the
SHA-256 list in `APPLY_ORDER.md` / `apply_freeze_patches.sh` stays valid.

Interaction (`INFERENCE`, consistent with 3.3): after 05, `criteria_order_rule` reads `text` and the comparison is
strict again; after 06/09 the F2 failure ("ops_completed … != stopped op …", not a "SAFE_STOP " message) stays among
the remaining ids of a stopped clean tour, as criteria.py's does (review F2).

## 5. What the coordinator must merge before running the after-pilot script

`PROPOSAL` (user approves merges):

1. **At merge 1, step 2b, merge `g7-verify-fixes` instead of `g7-repro-guide`** (it contains `g7-repro-guide`
   `58a70de` plus `bb87c1f` and this note; no frozen path, no controller path). `git merge --no-ff g7-verify-fixes`
   alone is enough; merging `g7-repro-guide` first and then `g7-verify-fixes` gives the same tree. It must be in
   place **before** the `rejudge` step: with `g7-repro-guide` alone, a PR2 tour whose first failing criterion is
   "5.4 missed-detections" (F1), or an unstopped tour with two ids in its first failing section, or a start-contact /
   magnet-geometry failure, or a jam-stopped turn with drive impulse ≤ 0, makes the re-judge disagree and the script
   STOP.
2. `post_pr2.sh` needs no change: its precondition checks `tools/verify_g4.py`, `tools/g4_criteria_dump.py`,
   `tools/verify_g1.py` exist (they do) and its parser reads unchanged line formats. Update the wording of merge plan
   9.6 step 2b / 9.8 (`g7-verify-fixes` for `g7-repro-guide`) when it is next edited.
3. Nothing else: no patch variant, no change to the freeze series, `SERIES_REAL` or `AWAITING_REVIEW_REAL`.
4. Expected re-judge output on PR2 (pre-freeze): a line `criteria.py within-section order (read as text): list …`
   and, for any tour whose first failing criterion differs only by that order, a `  note: <tid>: within-section
   order: …` line (report-only in `post_pr2.sh`). Any `DISAGREE` line remains a real STOP for the user; section 3.1
   lists the known causes, none expected from runner-written clean records.

Not done here (for the user): the Appendix A table should name "5.4 missed-detections" (`OTHER`) — a PREREG text
edit; the fault-tour differences of 3.1 / 3.2 before any fault-tour re-judge.
