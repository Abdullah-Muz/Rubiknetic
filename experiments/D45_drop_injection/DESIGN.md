# D45 — fault-injection test set for the A7d drop detector (design only)

UNSCORED. Design and preparation only, written 2026-12-12. No simulation was run, no tracked file was changed and
nothing is committed. Labels: FACT (checked in records or code), INFERENCE, ASSUMPTION, PROPOSAL. Nothing here is a
validated result.

Inputs: `experiments/D43_a7d_options/REPORT.md` (C2c and the injection list (a)-(d)),
`experiments/D40_pilot_rca/a7d/REPORT.md` (mechanism, the 6 recorded drops),
`docs/research/HANDOFF_DROP_DETECTION_PRACTICE_2026-12-12.md` (P1.4), the executor (`D28_g4_planner/seq_tour.py`,
`D26_handoff_pilot/handoff.py`, `signals.py`), `D28_g4_planner/README.md` (TF1-TF5 results), `select_faultpilot.py`,
DECISION_LOG P-181 to P-195, and `D41_rca_replay/README.md`.

Files in this folder:

| File | What it is |
|---|---|
| `list_handoffs.py` | Offline, read-only. Part 1 lists every recorded b_receive release with its geometry, times, V0 and C2c recomputed, and audit truth. Part 2 lists every b_receive op of every compiled plan, with an estimated start time, the P1 J3-wrap flag and the turn-before flag. |
| `handoffs_recorded.json`, `plan_b_receives.json`, `list_handoffs_out.txt` | Outputs of `list_handoffs.py`. |
| `select_trials.py` -> `trials_proposed.json`, `select_trials_out.txt` | Deterministic trial list: seed, hold, plan, fault op, stop-after, cost. |
| `sample_size.py` -> `sample_size_out.txt` | Clopper-Pearson bounds and the cost model. |
| `inputs/p1_scan_g4-carry-fixes_e4dfa46.json` | Copy of the D42 P1 continuity scan (`git show g4-carry-fixes:experiments/D42_carry_fixes/p1_scan.json`, branch head e4dfa46). |
| `run.sh` | WSL wrapper (offline scripts only). |

Rerun (WSL): `bash /mnt/c/dev/Rubiknetic/experiments/D45_drop_injection/run.sh list_handoffs.py`, then the same with
`select_trials.py` and `sample_size.py`. The first one takes about 5-10 min on a loaded machine (many npz reads over
/mnt/c).

## 1. What the records and plans say (FACT, `list_handoffs_out.txt`)

1. **There are 193 distinct recorded b_receive releases** (239 rows minus bit-identical reruns), by A's grasp:
   - A from -x face (horizontal, the D26 single geometry): 90
   - A from +y face: 64
   - E_z, A from above: 39, of which 27 are distinct (seed, plan, k)
   - The plan's A_gid (`:n+z:`) and the trace-derived approach direction agree on every row (0 mismatches).
2. **In every E_z receive, B's pads are on the cube's top and bottom faces** (`pad_axis` z):
   - all 39 recorded E_z releases;
   - all **255 E_z b_receive ops in the 132 compiled plans that contain one** (none has pad axis y).
   - Every non-E_z b_receive has pad axis y.
3. **28143 (the missed TF5 drop) was an E_z receive** (k = 3, op 5, pad axis z).
   - V0 mean was +0.507 N with slope −7.1 N/s, so V0 said ok. C2c also says ok: the mean is ≥ 0.11 N, so it never
     re-checks.
   - The cube fell about 20 mm onto B's open lower fingertip and later slid off (D28 README).
   - The other two TF5 drops (28134, 28144) were not E_z, and the cube fell clear of B.
   - INFERENCE: with B's pads on top and bottom and B open (86.8 mm against a 57 mm cube), **a TF5-style early release
     at an E_z receive puts B's open lower fingertip under the falling cube.** D43's injection (a), "E_z TF5-style
     early release", and injection (d), "28143-type partial load", are therefore largely the same experiment in the
     current plan space.
4. On clean E_z releases the first-window slope ranges from −12.5 to +10.6 N/s (median +1.1). 13 of 39 exceed
   S = 2.5 N/s, so C2c's re-check is common on clean E_z releases.
   - On the recorded E_z set: V0 fires 4 times (the three D10 stops and tour_dev2 29890 k5, −0.016 N); C2c fires
     0 times.
   - These are the data C2c was designed on. They are not held-out evidence.
5. **E_z receives that come early in a plan:**
   - 20 plans start with A's carry to the from-above grasp, so their E_z receive is handoff k = 1 (estimated end
     about 31 s simulated, about 7.5 min wall when the machine is quiet). These have **no turn before them**, so
     seq_tour's P-181 guard (`assert any(turn before FAULT_OP)`) does not allow TF5 there.
   - The earliest E_z receives that have a turn before them end at about 61 s (seq_178043, op 2) and about 100-110 s
     (k = 3).
   - Across plans, the median earliest E_z receive ends at about 179 s.
   - The start-time estimate (median op durations from D10) is off by a median of 0.0 s and by up to 20 s at the
     90th percentile (70 recorded b_receives).
6. Controller code at HEAD equals the pilot commit e3fa63b: `git diff --stat e3fa63b HEAD` over src, third_party_cad
   and the controller paths is empty. Prefixes of D10 seed/plan pairs can therefore be checked bit for bit against the
   D10 records, as D41 does.
   - **Note 2026-12-19 (`FACT`; see `STAGE0_READINESS.md`):** this no longer holds on `main`. The merges `30c7a7c`
     (carry and memory fixes, P-194/P-195) and `6b520cf` (C2c, P-198) changed `seq_tour.py` (+289/-27 lines) and
     `handoff.py` (preallocated trace) since `e3fa63b`. The bitwise prefix checks are still expected to pass
     (`INFERENCE`). P-194's 29899 regression was bit-identical on the carry fixes (`04365de`). D46 found the 29899
     regression bit-identical with C2c (`3d5f039`). P2 slows none of the 910 compiled carries (P-195). The
     `--prefix-check A05` run is the test of this inference.
7. **Validity of scoring V0 and C2c from one run** (code reading, `seq_tour.py` `release_checked`): the A7d decision
   is acted on only after `run_phase(H4_k)` returns. H4 lasts about 3.9 s (0.1 s ramp, 3 s span, open, 0.3 s). So B
   does not move during [t_sep, t_sep + 0.6 s].
   - C2c's re-check windows (up to 0.6 s) can therefore be computed offline from the recorded noisy samples of a run
     that executes V0 online. Both detectors are scored on the same trial.
   - This holds when t_sep + 0.6 s is before the end of H4; check it per trial.
   - The P-184 watch, which starts after an "ok" in a TF5 handoff, is scored from the same signals.

## 2. Injection classes: mechanism, robot-command check, machinery

All injections act only on commands or settings the robot itself issues. There are no state edits and no hidden
forces (P-16, CLAUDE.md).

| Class (D43 item) | Mechanism (robot command) | Geometry | Existing machinery? | New code |
|---|---|---|---|---|
| **A/D** E_z early release = 28143-type partial load ((a) + (d)) | TF5: A's ramped release runs after H1, before B closes (A's own gripper command schedule) | E_z (pad axis z) | **Yes, unchanged**: `seq_tour --fault TF5 --fault-op I --stop-after k`, I = an E_z b_receive with a turn before it | Only read-only audit hooks (D41 pattern) to log A's gripper actuator force and ctrl. These are not controller code. |
| A' E_z clear fall (optional, only if A/D gives fewer than ~10 clear falls) | A's ramped release after P1 (B still at its pre-grasp, fingers not under the cube) | E_z | No | New fault branch inside `b_receive` (a nested closure; a wrapper cannot reach it). Controller path, so a PROPOSAL that needs approval, a bit-identical clean regression and a pilot. |
| **B** B closed but weak | B's grip-force setting at the G2 minimum, 10 N (D26 F3: `TU.set_grip(m, calib, "B_gripper", 10)`, actuator force range 0.80) | A from -x: D26 single k = 1. E_z: the k = 1 E_z receives. | **A from -x: yes**, `D26 handoff.py --fault F3` (wrapper sets `RETURN = False`). **E_z: no.** | E_z needs a dev hook (outside FROZEN_PATHS, D41 style) that applies the 10 N setting at the first step of phase `P1_k`, while B is open and unloaded. It writes a model parameter (the gripper's force setting), not state. It is a command the robot can issue (G2 force 10-50 N; INFERENCE that a real G2 accepts a mid-task change; the P2 model treats it as "a model parameter set between episodes"). PROPOSAL. |
| **C** B axial slip with pads closed | B's axial grasp target short by s along its approach axis (D26 F2 generalised: 8 mm was tolerated) | A from -x: D26 single k = 1. E_z: needs new code. | **A from -x: yes**, `D26 handoff.py --fault F2`, with the wrapper setting the module constant `HO.F2_SHORT_M` = s (a fault parameter, not executor logic) | E_z: `tgt` is computed inside the `b_receive` closure. The faithful way is a new TF fault branch (controller path, PROPOSAL). A hook that rewrites `arm.p_d` every step is possible but fragile; not recommended. |
| **F** (supports P1.4) clear drop, B open | D26 F5 (A releases before B closes, pads horizontal) | A from -x, k = 1 | **Yes**, `D26 handoff.py --fault F5` | none |

On the wrapper rule: the conditions "development-only wrapper outside FROZEN_PATHS" and "only changes commands the
robot could issue" hold for:
- A/D, F, B-A-from--x and C-A-from--x: the executors run unchanged; the wrapper only selects fault options and module
  constants that the executor already exposes;
- B-E_z: a phase-boundary hook that writes the gripper force setting.

They do **not** hold for A' or for C-E_z, which need a new branch in seq_tour's `b_receive`. These must be approved
first, and the change must leave the clean path bit-identical, as P-184 and P-194 required.

Development wrapper (`inject.py`, PROPOSAL, not written):
- It calls `seq_tour.run` / `scored_tour`, or `handoff.run`, unchanged.
- It installs D41's two read-only hooks: `Handoff.__init__` capture, and `TwoArm.ctrl_step` with before/after hooks.
- Inside a window from `H1_k` to the end of the trial, the after-hook logs, at the 200 Hz monitor rate:
  - `d.actuator_force[gA]`, `d.ctrl[gA]`, `d.qpos[qgA]` (the logging D43 asks for);
  - per pad (A0, A1, B0, B1) normal and tangential force on the cube;
  - core pose in A's and B's gripper frames.
- For class B-E_z only, it applies one write (`set_grip`) at the first step of `P1_k`.
- Seed guard: refuse any seed in 28151-28199 or in 33000+.

## 3. Ground truth (audit only, never a controller input)

These are computed per trial from the trace (every 5 ms) and the audit log, over [H4_k start, end of the handoff or
SAFE_STOP settle]:
- **A's last contact** t_Alc: the last time either A tip carries > 0.5 N. This is the latency reference, following the
  P-185 (2) last-contact convention. The first-unsupported time is also reported.
- **Support count**: a gripper supports when both of its tips are > 0.5 N (`handoff.SUPPORT_N`). Also counted:
  unsupported samples after t_Alc.
- **Cube in B**: B tip forces, the core position and rotation in B's gripper frame relative to the end of H3, and the
  core height drop.

Outcome labels (first match, from t_Alc on):

1. **dropped (clear)**: no support, and both B tips < 0.2 N for ≥ 0.1 s, with the core falling > 5 mm. t_loss is the
   start of that interval.
2. **partial load (28143 type)**: no support, but one B tip ≥ 0.2 N for ≥ 0.1 s. Two sub-labels:
   - "rests": still resting at the trial end;
   - "rests then falls": t_fall recorded.
3. **slip in B**: B supports throughout, but the core moves > 1 mm or rotates > 2° in B's frame.
4. **held**: B supports throughout, with the core shift < 1 mm and the rotation < 2°.

Detector outcome:
- **TP**: a drop, partial-load or slip-loss label, and the detector fires.
- **FN**: the same labels, and the detector does not fire.
- **FP**: label held, and the detector fires.
- Latency is the decision time minus t_Alc, judged against HD's 0.2 s. It is also reported against
  first_unsupported and against t_loss.

`list_handoffs.py` already computes a coarse version of these labels for the recorded releases (its "dropped" label
covers the whole window, so 28143 shows "dropped"; the time-resolved labels above are for the new trials).

## 4. Expected outcomes and falsifiers

V0 = today's A7d (0.15 s mean ≥ 0.11 N). C2c = D43: re-check while mean < −0.11 N or slope > S ≈ 2.5 N/s;
fail-safe 0.6 s.

### A/D — TF5 at E_z (30 trials)

- **Recorded:** n = 1 (28143). Both V0 and C2c said ok. The P-184 watch caught it 2.5 s later.
- **Expected (INFERENCE):**
  - Most trials are partial load: the cube lands on B's open lower fingertip, about 15-20 mm below.
  - B's insertion (c1 14 mm, straddle 25 mm) is less than the cube's half-width (28.5 mm), so the centre of mass is
    outside the fingertip's footprint. Expect a short rest, then sliding off. Straddle is closer to the centre of mass,
    so it may rest longer.
  - Whenever the cube lands before or early in the window, the first-window mean is ≥ 0.11 N and both detectors miss.
  - **C2c can only turn a V0 detection into a re-check or a miss in this class, never the reverse.** They differ only
    when the mean is < 0.11 N and the slope is > S (the cube landing during the window).
  - Clear falls (if any) read flat near 0: both detect at t_sep + 0.15 s.
  - A side effect: in E_z A still presses about 3 N at 57-58.5 mm, so t_sep can come before A's last contact, and the
    decision may come before the cube leaves A. Score these as TP (B does not hold the cube) and report the negative
    latency.
- **Falsifiers:**
  - (D43 a) In any clear-fall trial, a first-window slope > S, or a C2c decision > 0.2 s after t_Alc while V0's is
    ≤ 0.2 s. Either falsifies C2c for this class.
  - Any trial where C2c is later than V0 at all (count; 0/30 bounds the rate at ≤ 9.5 %).
  - For (d): a partial-load trial detected by C2c's first window would contradict the "miss expected" premise. A
    partial-load class large enough to matter (for example ≥ 10/30) is the evidence for a separate rule, such as B's
    aperture or the P-184 watch made fast. That is a separate user decision.
- If fewer than ~10 of the 30 are clear falls, D43 (a) cannot be tested with TF5 in E_z. A' then becomes the only
  route, and it needs new code.

### Clean E_z (50 trials, held-out specificity)

- **Expected:** V0 fires on some trials (3/8 in D10; 4/39 in all records). C2c fires on none.
- **Falsifiers:**
  - Any C2c FP falsifies the "0 FP" basis of the recommendation (0/50 gives ≤ 5.8 % one-sided at 95 %).
  - Any C2c decision still unresolved at the 0.6 s fail-safe on a clean trial counts as an FP.
  - The first-window slope of every clean "suspect" (mean < 0.11 N) must be > S. A clean suspect with slope ≤ S and
    mean ≥ −0.11 N is a C2c FP.
  - S is re-estimated from all clean and drop windows (D43 item 4) and reported. It is not re-tuned on these trials.

### B — 10 N grip (10 A from -x via D26 F3, 10 E_z via hook)

- **Expected:** held in all trials.
  - Recorded: D26 F3 3/3 held, A2/I1 passed at 55.76-55.79 mm against a band top of 56.18 mm.
  - Pad friction is μ = 0.8 (`two_arm.PAD_MU`). The 0.88 N weight needs only about 0.55 N per pad with horizontal
    pads, and in E_z the lower pad carries it in compression.
  - In E_z, B's clamp force is internal, so INFERENCE: A's upward drag on B's wrist reading is about the same as at
    19 N. Expect V0 FPs at about the clean E_z rate, and C2c ok.
  - A grip setting below 10 N is outside the G2 spec (10-50 N; P2 `set_grip_force` clamps). It would also widen the
    closing aperture toward or past A2's band, so A2/I1 would block the release. **INFERENCE: a weight-driven drop with
    B closed and A2/I1 passed is not reachable with robot-issuable commands.** Class B is therefore a specificity test
    under weak grip.
- **Falsifiers:**
  - Any slip-in-B or loss at 10 N: a new mechanical finding; report it for engineering review, do not tune it away.
  - Any C2c FP.
  - D43's criterion "C2c fails if any detection exceeds 0.2 s where V0 would have met it" applies only to trials that
    lose the cube.

### C — short B insertion (C0 sweep: s = 8, 10, 11, 12, 13 mm, c1 insertion 14 mm, 2 seeds each)

- **Expected (INFERENCE):**
  - Small s: held. 8 mm was tolerated, with A2 at 55.09 mm.
  - Large s: B's pads slip off the edge while closing, the aperture ends below the band, A2 fails, B retries, then
    SAFE_STOP KNOWN. A never releases, so there is no drop.
  - An intermediate range may exist where A2/I1 pass but the cube pivots or slides out after A's release: a B-closed
    loss.
  - Such a loss is likely slow. If it ends after the 0.15 s window, V0 and C2c both say ok, and A7d (a one-shot
    window) misses it by design. Detecting it would need a continuous hold monitor, for example B's aperture against
    its band at every sample (HANDOFF note P2; P-195's carry rule is the analogue).
- **Falsifiers:**
  - D43 (c): any B-closed loss whose B aperture is inside the A2 band during the first window falsifies C2a's band
    assumption.
  - A C2c decision > 0.2 s after t_Alc where V0 ≤ 0.2 s falsifies C2c for this class.
  - If no s in the sweep gives "A2/I1 pass and loss", record a negative feasibility result: B-closed loss is not
    reachable at k = 1 within the interlocks. Class C1 (20 trials at the chosen s, E_z via new code) is then dropped.

### F — D26 F5 clear drops (20)

- **Expected:** detected by V0 and C2c alike at 0.15 s after t_sep. Recorded: 3/3, latency 0.044-0.057 s from loss.
- **Falsifier:** any miss or latency > 0.2 s.
- Together with the clear falls from A/D and the 6 recorded drops, this brings the injected clear drops to about 30,
  the P1.4 target (30/30 gives a one-sided 95 % lower bound of 90.5 % on detection).

## 5. Sample sizes (`sample_size_out.txt`; exact binomial)

| Goal | n | Bound if 0 events |
|---|---|---|
| C2c FP rate on held-out clean E_z | 50 (proposed) | ≤ 5.8 % (one-sided 95 %) |
| | 59 / 99 / 149 | ≤ 5 % / 3 % / 2 % |
| "C2c worse than V0" on TF5-E_z | 30 | ≤ 9.5 % |
| Detection of clear drops (A/D clear + F + recorded) | ~30 | ≥ 90.5 % detection (30/30) |
| Partial-load share in TF5-E_z | 30 | Clopper-Pearson half-width about ±18 % (for example 15/30: [31 %, 69 %]) |
| B (10 N) loss rate, per geometry | 10 | ≤ 26 % (screening only) |

- With one event, n must be about 1.6 times larger (≤ 5 % needs 93 trials).
- Trials within a plan, or sharing a seed with a twin, are correlated; report per-plan results as well (HANDOFF §E).
- The existing 24-26 distinct clean E_z records are design data and are reported separately, never pooled into the
  held-out bound.

## 6. Seeds and plans (`trials_proposed.json`; PROPOSAL)

**Seeds.** Only seeds that already have repository records are used. All of them are development data under P-193 (b).

| Executor | Seed range | Notes |
|---|---|---|
| seq_tour | 28100-28150 and 29875-29899 | 56 used here, each once, except the deliberate twins below |
| D26 singles | 29810-29849 | 40 used here, each once |

- No seed in 28151-28199 (asserted in both scripts) and none in the G4 scored blocks (33000+).
- Twins share a seed and plan on purpose: each clean twin E01-E24 with its TF5 trial, and B2 with the clean k = 1
  run.
- Seed reuse across different plans gives different trials: the plan sets the handoff sequence; the seed sets the start
  draw and the F/T noise stream.

**Plans.** Compiled development plans (`results/compiled/{pilot_d10, batch, batch_greedy}`, `d22_tour.json`).
- Excluded before the target op: P1-flagged J3-wrap carries, carry edge 6 (P-184) and turn edge 5.
- A batch_greedy plan is dropped when its executed prefix is identical to a batch plan's.
- Plans compiled before P1 are fine for development use. P-195 bars them only from the next pilot.

### Class A/D

- **Stage 0, 10 trials, about 4.7 h quiet / 11.5 h loaded:**

| Trial | Seed | Hold | Plan | Op | k | Note |
|---|---|---|---|---|---|---|
| A03 | s28147 | c1 | seq_528147 | 9 | 5 | D10 twin |
| A04 | s28148 | straddle | seq_528148 | 10 | 7 | the A7d FP handoff |
| A05 | s28150 | straddle | seq_528150 | 7 | 5 | the A7d FP handoff |
| A06 | 29899 | c1 | d22_tour | 8 | 5 | prefix checkable against `p184/regress` |
| A07 | 28100 | c1 | seq_178043 | 2 | 1 | about 61 s simulated |
| A08 | 28101 | straddle | seq_178025 | 4 | 3 | |
| A09 | 28102 | c1 | seq_178054 | 4 | 3 | |
| A10 | 28103 | straddle | seq_178020 | 5 | 3 | |
| A11 | 28104 | c1 | seq_178029 | 5 | 3 | |
| A12 | 28105 | straddle | seq_178037 | 5 | 3 | |

  The D10 twins' prefixes are bit-checkable against the D10 records. A04 and A05 inject TF5 at exactly the handoffs
  where V0 gave a false positive: the same handoff, clean versus dropped.
- **Stage 1:** A01 and A02 (the other D10 twins, about 307-315 s simulated) and A13-A30 (batch, k = 3-7, about
  109-219 s simulated). About 12.6 h quiet.

### Clean E_z, stage 1

| Trials | What they are | Cost |
|---|---|---|
| E01-E24 | clean twins of A07-A30 | |
| E25-E46 | the 22 k = 1 E_z receives (about 31 s simulated each) | about 7.5 min each |
| E47-E50 | further plans | |

Total about 19.8 h quiet. With fork amortisation (section 7) the twins cost about 2 h instead of about 11 h.

Caveat (INFERENCE): the D10 false positives were linked to about 1° of cube yaw built up over earlier handoffs. A
k = 1 E_z receive starts from a fresh grasp and may be easier, so report k = 1 and k > 1 separately.

### Other classes

| Class | Stage | Trials | Seeds and plans | Cost (quiet) |
|---|---|---|---|---|
| B | 2 | B1-01..10 (D26 F3) | 29810-29819 | about 2.1 h for B1 and B2 together |
| | | B2-01..10 (10 N hook, E_z) | the seeds/plans of E25-E34 | |
| C0 | 0 | 10 (D26 F2 sweep) | 29820-29829 | about 0.8 h |
| F | 1 | 20 (D26 F5) | 29830-29849 | about 1.6 h |

## 7. Machine time

**Cost model.** wall ≈ 70 s + r × (t_end + 1 s), with r = 12 s per simulated second on a quiet machine (D10) and
about 30 when loaded (D41 smoke: 32 at load 7-11).
- A trial must simulate from t = 0: the code has no state checkpoint, and the D41 replay also runs the whole prefix.
- `--stop-after k`, or D41's StopReplay before the next step, ends the trial right after the target handoff. That saves
  the tail, not the prefix. Prefixes are kept short by choosing early E_z receives (section 1.5).

**Totals** (`select_trials_out.txt`, single process): 130 trials, about 41.6 h quiet / 100 h loaded.

| Stage | Content | Quiet | Loaded |
|---|---|---|---|
| 0 | A/D 10 + C0 10 | 5.5 h | 13 h |
| 1 | A/D 20 + clean 50 + F 20 | 34 h | 82 h |
| 2 | B 20 | 2.1 h | 4.8 h |

- Peak RSS is about 0.6-0.9 GB per process (D41, D10). Run one at a time unless the user frees the machine.

**Fork amortisation (PROPOSAL, harness code, not controller code).**
- Run the prefix once to the start of `P1_k` (or `Z_k`), then `os.fork()` (WSL/Linux, OMP_NUM_THREADS=1, no
  threads). Each child runs one variant of the target handoff: clean, TF5, or 10 N hook.
- A child continues the exact process state, so trajectories are unchanged. Verify this once: the clean child of
  A04/A05 must be bitwise equal to the D10 record over the handoff.
- Saves about 9 h quiet on the clean twins. It also makes B-E_z at deeper (k > 1) handoffs cheap.
- Variants from one fork are paired (same cube state), not independent samples. Pairing is the point for twin
  comparisons; rates are still counted per distinct (seed, plan, k).

## 8. Staging and stop rules (PROPOSAL)

1. **Stage 0:**
   - A/D 10 and C0 10.
   - Before any fault run: one clean prefix check, A05's twin prefix against `s28150` up to `P1_5`, bitwise
     (D41 method).
   - Decide after stage 0, to the user:
     - the clear-fall versus partial-load split (whether A' is needed);
     - whether the C range exists (whether C1 is needed).
2. **Stage 1:** A/D 20, clean 50, F 20.
3. **Stage 2:** B 20 (B-E_z only after its hook is approved).
4. **Stop and report at once:**
   - any audit violation or numerical failure;
   - any C2c FP;
   - any loss under class B;
   - any trial whose prefix differs from its record where a bitwise check applies.
5. All results are UNSCORED development evidence. Negative results are kept. Thresholds (0.11 N, S) are not re-tuned
   on these trials. A re-estimate of S is reported only.

## 9. Needs user approval

1. Running any of this (MuJoCo time: about 42 h quiet / 100 h loaded in total; stage 0 alone about 5.5 h / 13 h)
   while the machine is shared.
2. The development wrapper `inject.py`, with read-only audit hooks (A gripper actuator force and ctrl at 200 Hz) and
   the seed guard.
3. The class B-E_z hook (one write of B's gripper force setting at the start of `P1_k`), as a robot-issuable command.
4. Optional: fork amortisation.
5. Only if stage 0 shows they are needed:
   - A' (release after P1) and C-E_z (short insertion at an E_z receive). Both are new fault branches in seq_tour's
     `b_receive` (controller path; bit-identical clean regression and a pilot before use).
   - Lifting P-181's "turn before" guard in a development wrapper, to use the cheap k = 1 E_z receives for TF5.
6. The ground-truth definitions in §3, and the falsifiers in §4, as the pre-stated scoring for this test set.
7. The seed and plan list in `trials_proposed.json`.

## 10. Limits

- Start times are estimates for the plans that have no record (90th percentile error about 20 s, about 4 min wall).
- The D26 single-run cost assumes `RETURN = False` (ends after HOLD, about 16.3 s simulated).
- The partial-load prediction and the moment argument for B's grasp are INFERENCE from geometry. They have not been
  measured.
- `list_handoffs.py`'s coarse labels cover a whole window; the time-resolved labels of §3 still need to be
  implemented in the scorer.
