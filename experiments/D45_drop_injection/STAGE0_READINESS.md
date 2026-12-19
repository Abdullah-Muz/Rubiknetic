# D45 stage 0: readiness review (2026-12-19)

**Status: `PROPOSAL` (review of tooling; nothing was run). UNSCORED development evidence if it runs.**

How this review was done:
- Branch `g4-d45-inject` (head `0e96cd7` at review start).
- Method: static reading, read-only git, and pure-Python checks. No MuJoCo model was built, and `inject.py` was not
  started, not even with `--dry-run`.
- Instead, its pure `validate()` was called from a scratch script on the main tree's plan files, read-only.
- The round-2 pilot (PR2) was running from the main tree. Nothing there was written, and `pilot_r2/run/` and
  `pilot_r2/logs/` were not read.

Labels follow `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## Verdict

**`INFERENCE`: ready to launch once the user has approved it and two branches are merged; there is no technical
blocker in the tooling.**

Findings from this review, with what was changed:

| # | Finding | Change |
|---|---|---|
| 1 | The README's stage-0 command lists used `;`, so they did not stop at the first nonzero exit, although DESIGN §8 item 4 requires that. Nothing logged the output. `inject.py` had no check for other MuJoCo jobs. | New launcher `run_stage0.sh`. |
| 2 | DESIGN §1.6 says the controller code equals `e3fa63b`. That is out of date. | Dated note added; the evidence that the prefix checks still hold is below. |
| 3 | The README's "tail" caveat does not apply to stage 0. | README corrected. |

No change was made to `inject.py`, `trials_proposed.json` or any frozen path.

## 1. Seeds (`FACT`, `trials_proposed.json` and `inject.seed_refusal`)

| Check | Result |
|---|---|
| Stage-0 seeds | seq_tour 28100-28105, 28147, 28148, 28150, 29899; D26 singles 29820-29829 |
| Any of the 130 trials in 28151-28199 (round-2 pilot, P-196; PR2 uses 28151-28160, and 28161/28162 if topped up) | none (96 distinct seeds) |
| Any trial in the G4 scored range 33000-33999 (`scored_list.SCORED_SEED_RANGE`) or above | none |
| `inject.py` guard | refuses 28151-28199 and 33000+ for every class; seq_tour only 28100-28150 / 29875-29899; D26 only 29810-29849 |
| Overlap with the D-3 smoke seeds (28135, 28137, 28139, 28141, 28143) | none in stage 0. Stage 1 uses all five, with other plans and outputs in its own folder (a scheduling question only). |

All stage-0 seeds already have repository records. They are development data under P-193 (b).

## 2. Plans and references (`FACT`, `validate()` on `/mnt/c/dev/Rubiknetic/experiments/D28_g4_planner`, read-only)

- All 20 stage-0 trials validate with no problem:
  - seed allowed and stage 0;
  - plan present;
  - target op = handoff k, an E_z b_receive;
  - a turn before it (P-181 guard);
  - `stop_after = k`.
- The six batch plans (A07-A12) are git-ignored. They exist only in the main tree, so the run must start there.
- SHA-256 prefixes (`inject.py` records the full value in each `summary.json`):

| Trial | Seed / hold | Plan | k | SHA-256 (12) | est. t_end (s) | wall quiet / loaded (min) |
|---|---|---|---|---|---|---|
| A03 | 28147 c1 | pilot_d10/seq_528147 | 5 | 028ba9b5d562 | 191 | 39.7 / 97.4 |
| A04 | 28148 straddle | pilot_d10/seq_528148 | 7 | 23fd16a623cc | 225 | 46.4 / 114.3 |
| A05 | 28150 straddle | pilot_d10/seq_528150 | 5 | 997dcfa8cf2b | 148 | 31.0 / 75.7 |
| A06 | 29899 c1 | d22_tour | 5 | 024881cdfd52 | 191 | 39.5 / 97.0 |
| A07 | 28100 c1 | batch/seq_178043 | 1 | 3e9fab11faa5 | 61 | 13.5 / 32.0 |
| A08 | 28101 straddle | batch/seq_178025 | 3 | 08fe8ac33e7c | 100 | 21.4 / 51.9 |
| A09 | 28102 c1 | batch/seq_178054 | 3 | a27e56c848db | 100 | 21.4 / 51.9 |
| A10 | 28103 straddle | batch/seq_178020 | 3 | 12dcc57ff7f6 | 109 | 23.2 / 56.3 |
| A11 | 28104 c1 | batch/seq_178029 | 3 | 8e4f82556b26 | 109 | 23.2 / 56.3 |
| A12 | 28105 straddle | batch/seq_178037 | 3 | 3a1f5997e401 | 109 | 23.2 / 56.3 |
| C0-8-1 .. C0-13-2 | 29820-29829 c1 | D26 single, F2 short 8/10/11/12/13 mm | 1 | – | 17 each | 4.8 / 10.2 each |

**Prefix references:**
- The D10 records `pilot_d10/run/results/D10/s2814{5..9}`/`s28150` `.trace.npz`/`.signals.npz` and
  `seq_dev/p184/regress/*_29899_c1.npz` are tracked in git.
- `prefix_ref` resolves for A03-A06; `--prefix-check A05` resolves to `s28150` up to `P1_5`.

**Controller code since the reference records (`FACT`):** `git diff e3fa63b main` changes `seq_tour.py` (+289/-27:
P2 start guard and carry speed caps, P4 carry-loss rule, C2c) and `handoff.py` (P-194 F2 preallocated trace).
`signals.py`, `two_arm.py`, `layout.py` and `src/rubiknetic` are unchanged.

`INFERENCE`: the clean prefixes up to `P1_k` / `H4_k` should still be bit-identical. The evidence:
1. P-194 acceptance (`04365de`): the 29899 c1 regression to handoff 5 was bit-identical on the carry-fix branch (1
   trace array and 407 signal arrays, 0 diffs).
2. D46 (`3d5f039`): the same regression was bit-identical with C2c.
3. P-195: P2 "shifts only s28149 op 14 of 22 D10 carries and slows none of 910 compiled carries", and s28149 is not
   in stage 0.
4. C2c returns "ok" exactly when V0 does (first-window mean ≥ 0.11 N). Each D10 handoff before the target passed V0,
   so it passes C2c with the same timing.
5. `TraceBlocks` gives the same array as the old list (its docstring; P-194 regression).

The prefix check runs first. A mismatch stops the series (exit 1) before any fault trial, which is DESIGN §8's
intent.

## 3. Launcher and logging

Two facts about `inject.py` itself:
- It has no `multiprocessing` and no `os._exit`, and runs one trial in one process. The 2026-12-19 tee hang
  (orphaned spawn workers holding the pipe) cannot happen with it.
- Its output goes to the terminal only, and the README's `;` lists did not stop on a nonzero exit.

**New file `run_stage0.sh` (`PROPOSAL`)**, modelled on `fault_smoke_d3/run_smoke.sh`. It runs in the user's
foreground WSL terminal as one `{ ...; exit; }` group.

| What | How |
|---|---|
| Sequence | 20 `--dry-run`s, then `--prefix-check A05`, then A03-A12 and C0-8-1 .. C0-13-2 (the README order) |
| Logging | each process through `run_logged` (`tools/run_logged.sh`, branch `g4-launcher-fix`) into `logs/<id>.log`, ending in `<id> exit N`; summary in `logs/STAGE0_PROGRESS.txt`, launch heads in `logs/HEAD_at_launch.txt`, then `logs/STAGE0_DONE`. `logs/` and `runs/` are git-ignored. |
| Stop rule | first nonzero exit -> "STOP AND REPORT", script exit 1 (DESIGN §8 item 4); Ctrl-C -> exit 130 |
| Continue | `--from <trial>` only after a reviewed stop. It requires `A05_prefix exit 0` in the prefix log. `inject.py` refuses a non-empty output folder, so a stopped trial is never overwritten. |
| Refusals before any simulation | `--approval P-NNN` must name a `docs/DECISION_LOG.md` row that mentions D45; `tools/run_logged.sh` missing; `pilot_r2/logs/PILOT_DONE` absent (P-198: after the round-2 pilot); D45 launcher files uncommitted or modified; any tracked change in the tree; another MuJoCo job (same list as the D-3 launcher, plus `run_smoke.sh`); a failing dry-run |
| Refusals in `inject.py` | MemAvailable < 2 GB (`--min-free-gb`), a reserved seed, a non-stage-0 trial, an existing output folder |

The D-3 launcher already refuses while any `D45_drop_injection` process runs, this one included. So D-3 and D45 cannot
overlap.

**Evidence (`FACT`, 2026-12-19):**
- Tests: 3 new static tests in `tests/test_d45_inject.py`:
  - `bash -n`;
  - the trial list equals the stage-0 ids of `trials_proposed.json` and the README loop, and the seeds pass the
    guard;
  - `run_logged` is used, the stop and refusal lines are present, and the dry-runs come before the first run.
  - Result: 127 passed (pure Python, no MuJoCo).
- Functional check of the script on a throwaway git tree in the scratchpad, with a fake `inject.py`:
  - no arguments: exit 2;
  - an unknown approval ID: refused;
  - a fake failure at A07: stopped with exit 1 after `A05_prefix, A03..A07`;
  - `--from A08`: ran the remaining 15 and wrote `STAGE0_DONE`;
  - a bogus `--from`: refused;
  - a modified `inject.py`: refused.
- In that check the real job test was replaced, because on this host it refused correctly: PR2's `run_pilot.sh`
  and `run.py` were running.

## 4. Machine time

- Cost model: DESIGN §7, wall ≈ 70 s + r × (t_end + 1 s), with r = 12 (quiet, D10) or about 30 (loaded).

| Item | Quiet | Loaded | Basis |
|---|---|---|---|
| A03-A12 (10 trials) | 4.71 h | 11.49 h | `trials_proposed.json` `wall_min_*` (`FACT`, sums) |
| C0 sweep (10 trials) | 0.80 h | 1.70 h | same |
| **20 trials** | **5.51 h** | **13.19 h** | the "~5.5 h" stated earlier (`FACT`) |
| `--prefix-check A05` (to `P1_5`, about 134 s simulated) | ~0.47 h | ~1.14 h | `INFERENCE`: t_end 148 s minus one b_receive (14.6 s median) |
| **Stage 0 total** | **~6.0 h** | **~14.3 h** | |

Notes on the estimate:
- **Tail after handoff k (`FACT`, from the plans):** zero for all ten A/D trials. Each target b_receive is followed
  directly by its a_receive (handoff k + 1), where `seq_tour` stops (`if k > stop_after`). The README caveat matters
  for stage 1 only.
- **Lower in practice (`INFERENCE`):** a TF5 trial that SAFE_STOPs at the target handoff (expected: A7d, the watch, or
  "A2/I1 failed (A separated)") ends before the estimated t_end.
- **Possibly higher (`ASSUMPTION`):** the audit hooks split `TwoArm.ctrl_step(n)` into n single steps with a Python
  `before()` and `after()` around each step. The quiet-host overhead of this has not been measured. D41's replays used
  the same pattern; its smoke ran at r ≈ 32 at load 7-11, which is the "loaded" column. Each trial's `summary.json`
  records `wall_s` and `audit_hook_wall_s`, so the first trial measures it.

## 5. Memory

- **Peak RSS** (`FACT`/`INFERENCE`): DESIGN §7 gives about 0.6-0.9 GB per process (D41, D10). Stage 0 runs one
  process at a time.
  - Growth: the post-F1/F2 slope read from the PR2 worker (D48, main `a25a4aa`) was 0.32-0.50 MiB per simulated
    second, so ≤ 0.12 GB over the longest stage-0 trial (A04, 225 s).
  - The audit rows are 56 float64 values per 200 Hz sample inside the window (H1_k to the end of handoff k, or the
    whole 17 s single). That is about 1-2 MB per trial.
- **Guard:** `inject.py` refuses to start a trial when MemAvailable < 2 GB (default `--min-free-gb 2.0`), checked
  before each trial.
- **`INFERENCE`:** no memory risk on this host with only this job running. `summary.json` records `peak_rss_mb` per
  trial.

## 6. What it needs from the user

1. **Approval to run stage 0**, recorded as a decision-log row that mentions D45. The launcher refuses without one.
   It covers:
   - DESIGN §9 **item 1**: machine time for stage 0 only, about 6 h quiet / 14 h loaded including the prefix check;
     stages 1 and 2 (about 36 h quiet) are separate;
   - **item 2**: the wrapper `inject.py` with its read-only hooks and the seed guard;
   - **item 6**: the ground-truth labels (§3) and falsifiers (§4) as the pre-stated scoring;
   - **item 7**: the stage-0 part of `trials_proposed.json` (the 20 trials above).

   Not needed for stage 0: item 3 (B2 hook, stage 2), item 4 (fork amortisation, not implemented), item 5
   (A'/C-E_z/turn-guard, not implemented).

   Sources (`FACT`): P-198 "Deferred: D45 stage 0 injection tests run after the round-2 pilot and before the freeze
   (separate approval of machine time and the inject.py wrapper)", and P-199 "Still open: ... D45 machine time and
   `inject.py`". P-188 does not mention D45.
2. **Order relative to D-3 and the freeze:**
   - P-198 places stage 0 after PR2 and before the freeze.
   - P-199 (3) places D-3 after PR2.
   - Both are one-at-a-time MuJoCo jobs (D-3 about 4-7 h plus about 0.5 h compile). Which goes first is open.
   - `PROPOSAL`: D-3 first, because it gates the freeze directly (P-188 D-3 a). D45 stage 0 is evidence for the C2c
     limits and feeds no freeze criterion.
3. **Merges:** `g4-d45-inject` (merge plan step 4) and `g4-launcher-fix` (step 1, for `tools/run_logged.sh`) into
   `main`, after PR2 has ended.
4. **Whether stage-0 evidence is committed:**
   - `runs/` is git-ignored.
   - `PROPOSAL`: commit each `summary.json` and the `logs/*.log` after the run, as D41's results were summarised, and
     keep the npz files out.

## 7. Exact launch command (after items 1 and 3; WSL, user's terminal, foreground, main tree)

```bash
cd /mnt/c/dev/Rubiknetic
git status --short                         # empty apart from untracked run/log folders
bash experiments/D45_drop_injection/run_stage0.sh --approval P-NNN     # P-NNN = the approval row of item 1
# after a STOP AND REPORT that the user has reviewed and decided to continue past:
bash experiments/D45_drop_injection/run_stage0.sh --approval P-NNN --from <next trial id>
```

Without the launcher, the README's command lines still work (same order and the same `inject.py` calls). Stop by
hand at the first nonzero exit.

## 8. After stage 0

- Read `logs/STAGE0_PROGRESS.txt`, then each `runs/<id>/summary.json`. It holds:
  - `score.label` and `score.detectors`;
  - `online_offline_C2c_agree`;
  - `prefix_bitwise` (A03-A06 and `A05_prefix`);
  - `stop_and_report`;
  - `peak_rss_mb` and `wall_s`.
- The stage-0 decisions go to the user (DESIGN §8 item 1):
  - the clear-fall versus partial-load split in A/D, which decides whether A' is needed;
  - whether a C range with "A2/I1 pass and loss" exists, which decides whether C1 is needed.
- Negative results are kept, and the thresholds (0.11 N, S = 2.5 N/s) are not re-tuned (DESIGN §8 item 5).

## 9. Limits of this review

- The launcher was exercised only on a fake tree with a fake `inject.py`. Its real first use is the user's run.
- The bit-identity of the prefixes on the merged code is an `INFERENCE` (section 2) until `--prefix-check A05` runs.
- The machine-time figures are estimates. Hook overhead on a quiet host is unmeasured.
