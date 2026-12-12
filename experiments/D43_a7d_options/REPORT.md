# D43 — offline evaluation of A7d replacement options

UNSCORED, post-hoc, offline (recorded signals only; no simulation). Written 2026-12-12 from the analysing agent's
report (the agent could not write this file). Scripts: `build_cache.py`, `common.py`, `evaluate.py`, `explore_*.py`,
`q.py`, `run.sh`, `run2.sh` (rerun: `bash run2.sh` in WSL). Outputs: `evaluate_out.txt`,
`evaluate_out_noise0.1.txt`, `evaluate_out_noise0.3.txt`, `results.json`, `results_noise*.json` (per-release
outcomes for every candidate). `cache.npz` / `cache_rows.json` are a local cache, not committed (rebuild with
`build_cache.py`).

Labels: FACT, INFERENCE, PROPOSAL. Nothing here is a validated result.

## Summary

- Recommendation (PROPOSAL, user decision): **C2c** — keep today's window and the 0.11 N threshold; add a re-check
  when the window mean is "reversed" (< −0.11 N) or "rising" (slope > S).
- On recorded data: 0 false positives in 193 clean releases, 5 of 6 recorded drops detected, drop latency unchanged
  (0.175–0.200 s).
- Main caveat: the slope criterion that separates the false positives rests on only 3 false-positive releases and
  5 drops.

## Data and online signals (FACT)

- Release set as D40 `variants.py`: 193 clean (D10 33, earlier tours 77, D26 singles 83) and 6 drops. 23 clean
  releases are A-from-above (E_z): 8 from D10 and about 12 distinct earlier ones.
- Online robot signals in `.signals.npz`: B wrist force `f` (world frame via B's own kinematics, 0.1 N noise,
  200 Hz), `tau`, `apA`, `apB` (gripper encoders), `track_mm`, `padA_z`. Not online and not logged: pad contact
  forces (trace columns 3–6 are audit truth), support count, A's gripper actuator force. Record rule `stop_mode` =
  "robot signals (P-181 R1); oracle audit only".
- A's gripper effort can be rebuilt from robot-side quantities: saturated position servo (P2: kp = f/0.05,
  kv = f/2.0), command = the controller's own release schedule, q = A's encoder; effort angle
  u = ctrl − q − 0.025·qdot correlates with the audit sum of A's tip forces at r = 0.999 over 117k samples;
  free-gripper level −2.1 to −2.6 mrad (per-release spring offset).
- Every recorded drop has B open (apB 86.8 mm); none has B closed on the cube.
- 28134's 0.98 s latency is an artefact: A's lower pad keeps carrying about 0.88 N for > 1 s, so the audit's "first
  unsupported" (both tips above 0.5 N) comes 0.83 s before t_sep.

## Results (FACT)

Noise-free encoders; threshold 0.11 N not re-tuned. Free parameters calibrated on two sources and evaluated on the
third (leave-one-source-out: D10 / tours / D26 singles). Slope limit S = 5 × the slope spread on settled windows:
2.59, 2.54, 2.15 N/s across folds. Latency vs the first unsupported step, drop order 29887, 29873, 29874, 28134,
28143, 28144 ("—" = 28143, missed).

| Candidate | Online signals | Clean FP /193 | Clean min (N) | Drops detected | Drop latency (s) | Clean decision after t_sep (s) |
|---|---|---|---|---|---|---|
| V0 current | B F/T, apA, padA_z | 3 (the D10 stops) | 0.216 | 5/6 | .200 .185 .175 (.98) — .190 | 0.15 |
| C1 three-way (mean < −0.11 N → re-check, up to 0.6 s) | same | 1 (s28147 k13, +0.064 N) | 0.216 | 5/6 | unchanged | 0.15 (max 0.30) |
| C2a suspect + apB in A2 band → defer | + apB | 0 | 0.216 | 5/6 | unchanged | 0.15 (max 0.30) |
| C2b suspect + rising slope > S → re-check | B F/T | 0 | 0.216 | 5/6 | unchanged | 0.15 (max 0.30) |
| **C2c = C1 + C2b** | B F/T, apA, padA_z | **0** | 0.216 | 5/6 | **unchanged** | 0.15 (max 0.30) |
| C3 E_z sep point 58.5 mm | + A approach class | 0 | 0.281 (E_z 0.809) | 5/6 | unchanged | E_z up to 0.985 |
| C4u window from A effort level | A encoder + own command | 22 | 0.143 | 5/6 | .105–.165 | 0.135 |
| C4r window from A opening rate | A encoder | 2 | 0.146 | 5/6 | .25–.30 | 0.225 |
| C4p window from A effort plateau | A encoder + own command | 3 (pad-vertical) | 0.127 | 5/6 | .235–.275 | 0.215 |
| C6 pads vertical → 58.5 mm, else C4p | + padA_z | 0 | 0.301 | 5/6 | .235–.275 (28134 .98) | 0.215 (max 0.47) |
| C6s = C6 + three-way + slope | + B F/T | 0 | 0.301 | 5/6 | as C6 | as C6 |
| X1 = C4u with 0.40 N threshold (exploratory) | | 47 | 0.401 | 6/6 | | |

Separating values (first window at the current aperture point):
- The 3 false positives: mean −0.648, −0.617, +0.064 N; slope +10.60, +8.85, +5.63 N/s; apB inside the band; their
  second window reads +0.567, +0.360, +0.766 N (ok).
- The 5 detected drops: mean −0.033 to +0.013 N; slope −0.71 to +0.50 N/s.
- Slope margins: lowest FP slope 5.63 N/s ≈ 2.2 × S; highest drop slope 0.50 N/s ≈ S / 4.3–5.2.
- 28143 (cube on B's open fingertip): mean +0.507 N, slope −7.1 N/s — missed by every candidate except X1
  (47 false positives).

Evidence behind the margins: slope and reversed criteria rest on 3 distinct FP releases (all D10, all E_z) and
5 drops (3 F5 singles with A from +x, 2 TF5); none of the detected drops is E_z; the clean minimum 0.216 N rests on
about 12 distinct earlier E_z releases plus D10's 8.

Encoder noise (0.1 / 0.3 mrad; an assumption-based robustness check, encoders are noise-free in the simulator):
C2a, C2b, C2c stay at 0 FP and 5/6 drops; V0 rises to 4 FP at 0.3 mrad; C4p 1 / 24 FP, C4r 15 / 61, C6 0 / 10;
C6s "6/6" at 0.3 mrad is an artefact (window opens before A has let go).

## Reading (INFERENCE)

- C1 alone is not enough: s28147 is "no-load" by value; only its rise separates it from a drop.
- Rising vs flat is the key difference: in the false positives A's friction drag decays and Fz climbs toward
  +0.88 N; a dropped cube leaves Fz flat near 0. Consistent with the D40 mechanism, shown on 3 releases only.
- C2a separates every recorded case trivially (every recorded drop has B open); untested for drops with B closed.
- Starting the window from A's effort (C4/C6) addresses the cause but misses the 0.2 s limit (0.235–0.30 s), needs
  a pad-vertical exception and is noise-sensitive.
- C3 adds up to about 1 s latency in the E_z class and cannot be validated without an E_z drop.

## Recommendation (PROPOSAL, user decision): C2c

1. Keep the window start (57.0 / 58.5 mm) and the 0.11 N threshold (P-182 basis unchanged).
2. 0.15 s mean >= 0.11 N: ok.
3. Mean < −0.11 N (reversed) or least-squares slope > S (about 2.5 N/s; rising): evaluate the next 0.15 s window
   instead of stopping.
4. Otherwise (no load, flat): SAFE_STOP, as now.
5. Fail-safe: still unresolved 0.6 s after t_sep → SAFE_STOP.
Also log, without acting on them: B's aperture-band status and A's rebuilt effort u at each decision.

Open risk (INFERENCE): a real drop whose first window is rising or reversed would be delayed 0.15 s per re-check (up
to 0.6 s). No recorded drop does this; must be tested by injection before scored use. 28143-type partial-load drops
remain undetected under every option.

## Needs new logging, a replay, or injected faults

1. D41 replays of s28148 k7, s28150 k5, s28147 k13: C2c must decide ok; first-window slope must exceed S and match
   the record within F/T noise (slope sd about 0.42 N/s). Log `d.actuator_force[gA]` and ctrl; the effort
   reconstruction is falsified if r(u, actuator force) < 0.99.
2. New logging: A's gripper actuator force and ctrl in every record.
3. New injected drops scored against audit truth: (a) E_z TF5-style early release — C2c must detect within 0.2 s of
   A's contact end; falsified if any trial's first-window slope exceeds S; (b) B closed but weak (<= 10 N), in E_z
   and A-from-+x geometries — C2c fails if any detection exceeds 0.2 s where V0 would have met it; (c) B axial slip
   with pads closed (tests C2a's band assumption); (d) 28143-type partial load (miss expected; needs a separate rule).
4. Clean regression: 0 false positives; report the first-window slope of every clean suspect and every drop so S
   can be re-estimated on more than 3 + 5 releases.

## Caveats

- The effort reconstruction assumes the release starts at the first H4 sample (within 5 ms) and uses the P2 gains;
  A's actuator force was never logged.
- Small numbers: 3 false positives, 5 detected drops, no detected E_z drop.
