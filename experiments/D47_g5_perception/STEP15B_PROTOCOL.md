# D47 step 15b protocol: optics- and noise-aware `poor_alignment` floor (DEVELOPMENT; UNSCORED)

Written, committed and pushed on 2026-12-20 BEFORE any step-15b code change, diagnostic, tuning or estimate
(`PROPOSAL`). Register item R04 (second half) and R10 (`G5_OPEN_DECISIONS.md`); plan in `G5_STATUS_2026-12-20.md`
section 4. Development only: existing images, no render, no MuJoCo stepping, no new seed block. The user's decisions
E4-1 / E4-2 (R02 / R03), R09 and R10 stay open; nothing here adopts a design camera, freezes a setting for S2 or
decides how PH-3 is worded.

## B0 Disclosure (what was seen before this protocol)

- Committed counts only: step 14 (= step 13 on Bayer levels) has 5 `poor_alignment` faults in 264 unperturbed
  step-9 battery camera images at nominal (2 / 2 / 3 faults of all kinds per seed), 15 on step-10 view 2, and on the
  step-13 tuning set at pessimistic 17 `poor_alignment` in 88 images (`noise_dev.py` c7 comment). AE single view at
  pessimistic is 0/78.
- No per-camera alignment score under noise has been looked at for this protocol. The step-12 RCA (README step 12)
  showed that for the sticker gates the optics (Bayer mosaic + bilinear demosaic, blur) cost far more than temporal
  noise (temporal only 15/22, optics only 0/22); it did not look at the alignment floor.
- Arithmetic done while writing (`INFERENCE`, not a measurement): the floor test compares the best shift score
  s = mean over stickers of (mean brightest channel inside) - (mean brightest channel on the border ring) with
  `align_min_score` x e = 0.08 e. For a dark border of about 0.1 x e x 255 DN at e = 0.25, the EMVA temporal s.d. at
  the nominal camera (K = 255 / 9,503 DN/e-, read 2.2 e-) is about 0.5 DN, and the upward bias of the maximum of three
  such channels about 0.4 DN = 0.0017 in score units, about 8 % of the floor 0.02 (pessimistic, +12 dB: about
  0.003, 15 %). Temporal noise alone is therefore not expected to explain the faults; the border is only about
  1.5-3.5 px wide in these images (sticker half 6.5 mm, cubie half 9.475 mm, f = 579 px at about 0.5 m), so
  blur and demosaicking can mix sticker and border light at the score's sample points. The status note's phrase "the
  floor can only move by the EMVA-predicted noise" is therefore broadened here to the declared camera's predicted
  optics (PSF and colour-filter demosaic), which are camera metadata like the pixel format of step 14. The diagnostic
  B2 tests this inference before any candidate is chosen.

## B1 Material

- Existing images and the step-12 noise keys only (`evaluate_noise.Noise`, root 4713, harness range 4700-4748). New
  frames for the floor battery (B5) use the same root with new `kind` values 5-8 (no new seed block).
- **TUNING SET** (the only material looked at while choosing a candidate): the 22 step-9 battery states, view 1 with
  auto-exposure as rule N3, noise seed 0, levels none / low / nominal / pessimistic (stress diagnostic only), the
  factor variants of B2 (nominal keys, seed 0), and the floor battery B5 on the same 88 camera images, seed 0.
- Everything else (noise seeds 1 and 2; step-8, step-10 view 2, fixed-exposure, bumped, misaligned-layer and
  real-pose sets; N1-N3; the step-10 bump ladder) is used only in the final check B6. It is still development
  material, so B6 is a development check, not held-out evidence.

## B2 Diagnostic (step-14 estimator, before any change)

On the tuning set, per camera image: best score, median score, exposure e, floor 0.08 e, number of stickers, fault
code, for the variants nominal, nominal without Bayer, nominal without blur, temporal noise only (`noise_dev`
definitions), and the levels none / low / nominal / pessimistic. Reported: for every camera faulted
`poor_alignment` at nominal or pessimistic, its score under each variant.

Decision rule, fixed now: candidates of family F-OPT (B3 a) are tried first. Family F-NOISE (B3 b) is tried only if
at nominal at least one `poor_alignment` fault remains under "temporal noise only" (i.e. temporal noise alone can
push a camera under the floor).

## B3 What may change (estimator side only; new `EstimatorConfig` fields, default OFF)

Only the `poor_alignment` floor test in `align_cameras`: the fault is raised when best < floor_eff instead of
best < 0.08 e. The score surface, the shift (plateau centroid), `alignment_at_bound`, the edge alias test, the drop of
faulted cameras, exposure scaling and every other gate are unchanged.

- **(a) F-OPT, predicted optical contrast.** floor_eff = 0.08 e x kappa, with kappa = s_cam / s_ideal computed per
  camera from the projected sticker geometry only (calibration + assumed pose; no image content): s_ideal = the
  frozen score at shift 0 on a synthetic image of the kept stickers (sticker area 1, everything else 0; 2 x 2
  sub-pixel coverage); s_cam = the same score after the declared camera's optics: a Gaussian PSF of
  `align_floor_psf_px` (design value 0.5 px = the nominal sensor model's ASSUMPTION A-N6, given as camera metadata
  for every image) and, only when the resolved config declares a colour-filter mosaic (`cfa` set, i.e. BayerRG8),
  RGGB sampling + bilinear demosaic. kappa is clipped to [`align_floor_kmin`, 1] with `align_floor_kmin` = 0.5 fixed
  now, so the floor never drops below half the step-14 floor. Two sticker colour models (field `align_floor_model`):
  "white" (equal signal in all three channels) and "mono_rb" (signal in the red channel only: the worst colour for
  an RGGB mosaic, a quarter of the photosites).
- **(b) F-NOISE, predicted temporal bias (only under the B2 rule).** floor_eff = 0.08 e - 2 x (predicted upward
  bias of the border's brightest channel - that of the inside), from the EMVA temporal variance with the nominal
  data-sheet constants already in the step-13 config (`noise_k_dn_per_e`, `noise_read_e`, `noise_wb`) at the
  camera's own median border / inside DN; same kmin clip.

Not changed (frozen as in protocol D3 of step 13 and P2 of step 14): every step-14 setting, tau_facelet,
max_unknown, colour model, completion, centre / blank checks, FK mask, sticker and ring gates, min_intensity,
at_bound, the alias test and its margin, fusion and verification, layer test, auto-exposure, the sensor model, every
signed-off gate's FROZEN_PATHS. Step-15b config = STEP14 + the chosen floor fields (pixel-format resolution as in
step 14).

Candidates, in this order, at most these five (every one tried is listed with its tuning-set result):
c1 F-OPT white; c2 F-OPT mono_rb; c3 F-OPT white with psf 0 (demosaic only, Bayer-declared images);
c4 F-NOISE (only under the B2 rule); c5 c4 combined with the better of c1 / c2 (only under the B2 rule).
Stopping: the first candidate that on the tuning set gives 0 `poor_alignment` on the battery cameras at nominal
seed 0, keeps the B5 hard lines (black frames all faulted) and is not worse than step 14 at none / low / nominal in
identified states. If none qualifies, the candidate with the fewest nominal `poor_alignment` faults among those
keeping the B5 hard lines goes to B6, and the miss is reported.

## B4 Targets (stated now; judged on the final check B6 and the B5 / bump checks; not changed after they are seen)

- **T1 (hard)** 0 confident-wrong states in every cell at every level (single view, fused, N1-N3, bumped, real pose)
  and in the camera-swap estimates of B5. A violation: the candidate is NOT proposed (negative result with RCA).
- **T2** none and low, per seed, not worse than step 14 (`results_noise14.json`) in AE single view (step 9 + step 8),
  step-10 view 2, fixed exposure and fused.
- **T3** nominal not below step 14 in any of those cells (fused >= 63/66, AE single view >= 25/78, view 2 >= 28/66,
  fixed exposure >= 40/99).
- **T4 (main)** unperturbed step-9 battery cameras at nominal: 0 `poor_alignment` in every seed, and all camera faults
  <= 2 per seed (the original step-13 T5). Reported, no line: the same counts on step-10 view 2 and the fixed sets,
  and at pessimistic.
- **T5** pessimistic AE single view >= 15/78 (the original step-13 T4). Judged and reported either way.
- **T6 bumps and layers.** (i) Alignment-only re-run of every `alias_margin.jobs()` case (7,043: exact, misaligned
  layer, jitter, 6 rendered bumps, the 3,520-case ladder, c704) at level none with the step-14 and step-15b configs
  (both resolved for RGB8): exact images 0 false faults, rendered bumps 6/6 faulted, ladder and c704 bumps 0 missed
  (missed = neither faulted nor compensated within 2 px, `alias_margin.caught`). (ii) The same for the 3,520 ladder
  cases and the 6 rendered bumps at nominal, seed 0 (BayerRG8): step-15b missed bumps <= step-14 missed bumps.
  (iii) Final-check bumped sets 5C / 6G: 0 confident-wrong, the bumped camera faulted or the state UNKNOWN. (iv)
  Layer test: no KNOWN-and-unflagged misaligned case, 0 false flags.
- **T7 floor battery (B5).** Hard: every black frame faulted (any code) at every level and seed under step 15b; the
  cyclic camera swap gives 0 confident-wrong (T1). Reported, no line: faults under undeclared under- and
  over-exposure for step 14 and step 15b, with every case faulted by step 14 but not by step 15b listed.
- **T8** all perception tests pass (210 before this step); the new fields get tests (default OFF leaves every
  existing config unchanged; kappa = 1 for no PSF and no mosaic; kappa within [kmin, 1]; kappa from geometry only,
  equal for two different images of the same camera and pose; a black image is still faulted).
- **SUCCESS** (the step-15b floor is proposed to the user as a development change for E4-2 / R10): T1, T2, T3, T4,
  T6, T7 hard lines and T8 met. T5 is reported as met or missed. **FAILURE:** T1 or a T7 hard line missed (rejected);
  T4 missed (R10's fallback "split the criterion, disclosed" stays the proposal); T2 / T3 / T6 missed (reported with
  the paired differences; not proposed). No re-run with other settings inside step 15b.

## B5 Floor battery (camera level, alignment only, plus full estimates for the swap)

For each of the 88 battery camera images (rule N3 frames as read, with their exposure metadata e), four
manipulations of the noiseless render before the sensor model, noise keys kind 5-8:
M1 black (render x 0), M2 undeclared under-exposure (render x 0.1, metadata e unchanged), M3 undeclared
over-exposure (render x 4, clipped to 255, metadata unchanged), M4 camera swap (camera i gets camera (i+1) mod 4's
frame, its own calibration and e). M1-M4 at camera level with `align_cameras` (step-14 and step-15b configs, identical
inputs); M4 also as full estimates (all four cameras swapped, 22 states per level and seed). Tuning: seed 0 only;
final: levels none, low, nominal, pessimistic, seeds 0-2.

## B6 Final check

`evaluate_noise.py` rule N0-N6 re-run UNCHANGED (same material, levels, seeds, keys, tallies, intervals) with only
the estimator config replaced (`D47_PIPELINE=step15b`, result suffix `15b`; earlier result files untouched), in the
12 level shards of step 14. Then B5 at every level / seed and the T6 (i)-(ii) alignment-only checks.

## B7 Rules

- One process at a time; peak RSS below 1.5 GB; `free -g` available >= 5 GB before each start (else wait); nothing
  new is started while a G4 round-3 compile / pilot job (`compile_plans.sh`, `run_pilot.sh`, `E9_scored_g4/run.py`)
  runs. No render, no MuJoCo stepping.
- Results in `results_step15b_*.json` / `step15b_*.log` / `results_noise15b*.json` in this folder and a README
  section "Step 15b". Step-14 and step-15a files are read only.
- Labels: every number is `DEV` (unscored, development material). No DECISION_LOG, master-spec or frozen-file edit.
