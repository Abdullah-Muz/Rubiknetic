# Independent review of the v3.1 code: memory and restart rule (UNSCORED; REVIEW DRAFT)

2026-12-23. Reviewed: `da0a8b1b..1c3ebe7c` (draft v3.1, `V31_CODE_STATUS.md`, code). Same reviewer as the v2 review and the v3 closure check. MuJoCo
blocked, one Python process at a time, at least 9650 MB available. Nothing under `pilot_r3/run` or `pilot_r3/logs` was read or listed.
Labels: `FACT` (test or code read), `INFERENCE`, `PROPOSAL`.

Attack tests: `review_tests/test_review_v31_code.py`, not part of the suite: 3 pass, 14 are strict expected failures. Each states the behaviour I ask for
and names its finding. Memory values and `/proc` are made up; two tests use the runner's real process pool and real signals.

## Verdict: READY WITH CHANGES. `RESUME_ENABLED` stays off

- **An honest run with one outside crash passes** (`FACT`), also through the real pool: once ended by the runner at low memory, once killed by a signal while paused.
- Two crashes of one solve, an altered or missing evidence file and a dropped attempt are caught.
- **But an inside crash can still be called "outside"** (A1, A2), and the readings that decide can be added by hand (B1).

## 1. Earlier findings

| Id | Status | Evidence |
|---|---|---|
| D1 | CLOSED | the re-run keeps the log; `--neutral` compares a separate run and cannot void anything |
| D2 | CLOSED | `g6_runner.py` leaves before every check that uses X; `start_outcome` has no X as input. Camera lists cannot start yet |
| D3 | CLOSED | v3.1 §3.1: item 5 only after all registered solves |
| D4 | **PARTLY** | the new rule is better and its figures are right (§5), but it has no minimum number of operations (G1) and no program applies it |
| D5 | CLOSED | missing or incomplete log: not solved, and the run can become final |
| D6 | **PARTLY** | the memory watch works; the restart rule has the gaps below |
| D7 | CLOSED | 43.1 h under 60 h and 18.5 h under 20 h recompute; the draws are named |
| N1 | **PARTLY** | one simulation, leaks closed on paper; the executor does not exist and depends on G5 |
| N2 | CLOSED | log applied, second path through `qpos`, trace comparisons counted. Both scorers receive the *same* pose result, so this one check is not made twice. No real run yet |

## 2. Attacks on the crash rule

### High

- **A1. A crash of our own program reads "external".** `FACT` (real pool): the worker ended itself with a segmentation fault. During the same solve another project's
  process had been killed for memory, and free memory had dipped once below 2 GB. Result: external, restart. The rule never looks at **how** the worker ended.
  The runner is the worker's parent and can read the exit signal: 9 for a memory kill, 11 or 6 for a crash.
- **A2. The proof is not tied to the time of the crash.** `FACT`: one low reading, four normal ones up to 10 GB, then a crash: external. The counter of memory kills is
  compared with the *beginning* of the solve, up to 12 hours earlier. On this machine nine kills were counted since one boot, so it will often have risen.
- **B1. Readings can be made up.** `FACT`: the runner had died with no proof. One line "0.9 GB" added by hand to `memory.jsonl` before `g6_exec.py interruption` gave external. The log is not
  chained, and its hash is stored nowhere.

### Medium

- **B2. A later restart of WSL proves an earlier crash.** `FACT`: see §3.
- **A3. The real error can be lost.** `FACT`: the solve ended with its own `MemoryError`, writing the evidence failed (disk full), and WSL was restarted later: external. The command always
  assumes "killed" and "no error". Write the error to the registry first.
- **A4. Our own leak is not seen if it is in swap.** `FACT`: `own_memory_gb` counts `VmRSS` only. 0.3 GB resident with 5 GB in swap reads 0.3. Add `VmSwap`. The PR3 tool review met the same trap.
- **B3. The mark "a verdict was run" can be deleted**, and a verdict on a copy of the folder leaves no mark. `FACT` for the deletion. Put the mark into the registry.
- **B6. Other tools open the records without a mark.** `FACT`: `g6_rescore.rescore` returns the pass or fail of every recorded solve for a run without evidence. As read, `g6_pose_rescore.py` opens them too.
- **C1. An honest kill can void the run.** `FACT`: if the runner dies after the registry line and before the BEGUN line, nothing was simulated, but every resume is refused and the run is INVALID
  for good. The window is short; the damage is 8 to 16 days of results. Allow exactly this case: a last registry line without a BEGUN line, and no trace of the solve.
- **C4. Pauses use up the time cap** (`INFERENCE`, code read). `wall_s` contains the pause, up to 6 hours each. On a slow machine the 71 h block cap for stage S leaves only 9 h over the solves (meant for
  compiling), so two long pauses can leave solves unstarted, and these count as failures. This contradicts v3.1 §6.2. Subtract logged pauses.

### Low

- **B4.** `FACT`: deleting `memory.jsonl` after the run changes nothing: still REPORTED. A run whose watch never worked looks the same.
- **B5.** `FACT`: evidence written *after* the restart is accepted if the refusal was bypassed. The order of the registry lines shows it; check it.
- **B7** (read): the combined verdict does not show interruptions of the reproducibility re-run, although "every attempt in every report" is the rule.
- **C2.** `FACT`: one unreadable value among the last ten turns an honest stop after a 6-hour pause into "unproven", which ends the run.
- **C5** (read): if the runner dies while the worker is paused, the worker stays halted and keeps its memory. The command refuses ("still alive") and does not tell the operator what to do. Name the
  process and the command that ends it.
- **C6** (`INFERENCE`): `wsl --terminate` restarts the distribution but not the kernel, so `boot_id` stays the same and an honest case reads "unproven".

### Do the fixtures match what the runner writes?

**Mostly yes** (`FACT`). STARTS, BEGUN, ledger, registry and evidence come from the runner itself, not from made-up text, so the PR3 mistake is not repeated. Two gaps:
- The made-up memory lines have no `time`, and log 0.34 GB as "run". The real watch would write "pause", then "stop", and end the solve itself.
- No interruption test used the real pool. All ran in one process, where the watch is never called. My two pool tests close this gap; put them into the suite.

## 3. What should count as proof of an outside crash?

**A deliberate `wsl --shutdown`: not acceptable as "proven outside".** The program cannot tell it from a reboot, and today it even covers a crash that happened hours before (B2). The
gain from cheating is small: if solves repeat exactly, the restart gives the same result, and a restart never counts for k₁ or item 4. The honest wording matters more.
`PROPOSAL`, fixed before the first run:
1. A restart counts only if the last 30-second line is at most 60 seconds older than the end of the old kernel's life, so that crash and restart are one event.
2. The operator states in the evidence file whether the restart was deliberate. A deliberate one during a solve is an own interruption: **failed solve**.
3. The report says "the machine was restarted; reason as stated by the operator", not "proven".

**Should the runner write its own state every 30 seconds? Yes.** Half of it exists. Add to each line: the kill counter, `boot_id`, the worker's process number, its `VmSize`, `VmRSS` and
`VmSwap`, whether it is paused, and the hash of the line before. Store the last hash in the registry when a solve begins and ends. Then, without administrator rights, "outside" needs all of:
- exit signal 9, **not** sent by the runner;
- the kill counter rose between the last two readings, not since the beginning;
- the last reading before the crash is below 2 GB;
- the worker's size, swap included, was normal in that reading.

What is still missing against PR3's standard is the kernel's own line naming the victim. `INFERENCE`, not tested here: if the runner is started in its own control group, the file
`memory.events` of that group counts memory kills of **its own** processes and can be read without administrator rights. That would be nearly direct proof. Otherwise the
report must say: "that our worker was the victim is an inference from signal, time and size".

## 4. Can a pause change the physics?

**I found nothing that depends on real time in the stepping code** (`FACT`, search over the frozen executor files and the folders they load): `perf_counter` and `sleep` fill
`wall_s` fields, print progress or serve a viewer. There are no timers, threads or time-outs, and I saw no random generator without a seed. Not covered: MuJoCo's compiled code.
- The author's test proves less than it says: it allows clock calls in any function named `run`, and `seq_tour.run` **is** the whole tour. My search covered that function by hand. Forbid them there.
- The bitwise comparison of a paused and an unpaused tour stays necessary, after PR3.

## 5. The go rule, recomputed

My own simulation of the arithmetic (60,000 draws per cell, real spread of solve lengths):

| True rate | No failure ends a solve | Every failure ends it | Rate differs from solve to solve |
|---|---|---|---|
| **1 % (good), stopped** | **5.9 %** | **7.9 %** | 8.9 % |
| 1.51 %, passes | 71 % | 74 % | 76 % |
| 2 %, passes | 42 % | 52 % | 57 % |
| 3 %, passes | 8 % | 18 % | 24 % |
| **4 % (poor), passes** | **0.7 %** | **4.7 %** | 8.2 % |

- **The claims of 5-8 % and 1-5 % are confirmed** under independence. If failures cluster by solve, a poor robot passes in about 8 %. Together with the S1 line a good robot is stopped in up to 9.3 %.
- **G1, Medium: no minimum.** `FACT`: `go(1, 0)` and `go(50, 0)` say "go". Solves that crash without a record add no operations and no failures, so six crashes and one clean short solve pass.
  Require all 7 solves to have a record and at least 300 operations, and count a failed solve without a failing operation as one failure.

## 6. May `RESUME_ENABLED` be switched on?

**Not now.** Conditions:

| For | Needed |
|---|---|
| preparation solves | A1, A2, A3, A4, B1, B2 and C1 fixed; my tests for them pass as ordinary tests; the two pool tests are in the suite; one bitwise pause test on a real tour after PR3; a decision-log row |
| registered solves | also B3, B5, B6, B7, C4, and the 30-second log of §3 |

No third full review is needed for the first line: a check that the tests flip and that the honest cases still pass is enough. Until then a run without a resume is safe: it stops, and nothing is counted wrongly.

## 7. Decisions for the user

1. Is a deliberate restart of WSL during a solve a failed solve? I recommend yes.
2. Is the proof of §3 without the kernel's own line good enough for registered solves? I recommend yes, with the stated wording.

## 8. Not checked

The author's 764 tests; the S1 launcher beyond reading; a real tour, pause or memory kill; a real restart of WSL; whether `memory.events` works here; the camera module beyond reading.
