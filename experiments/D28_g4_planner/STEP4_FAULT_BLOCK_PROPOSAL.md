# G4 step 4: injected-fault block inside tours with turns (design approved P-181; UNSCORED)

Status: APPROVED as recommended (P-181, 2026-12-08); not yet implemented. Nothing here has run. Scope: P-178 step (4), "an injected-fault
block inside tours with turns (bounded stop, no hidden reset)". It addresses VALIDATION_PLAN G4 item 5: "Failed
manipulations trigger bounded retry/replan/stop, not a hidden reset."

## 1. Starting facts

- `FACT` (code, `seq_tour.py:612-615`, `tour.py:620-652`): both tour executors stop a tour when the turn **oracle**
  reports a failed turn (`ok_oracle`, from `ro.observe`, the simulator's true cubie poses). That is a harness stop,
  not a controller decision. HD §3 requires abort rules on robot signals only. If the scored G4 run kept that stop,
  item 5 would rest on privileged state.
- `FACT` (code, `two_arm.py:780-805`): every turn runs through G2's `arm.move`, whose roll is guarded by robot
  signals only: the wrist F/T torque about the tool axis (|τ_z| > `FT_STOP` = 1.0 N·m on 2 consecutive 200 Hz
  samples) and the J7 stall rule (following error > 2° for 0.02 s). Either freezes the roll and opens B. The result is
  logged per turn as `jam_stop`.
- `FACT` (code, handoff path): online in tours today are A2/I1 (receiver aperture/witness → one retry from H1 → second
  failure SAFE_STOP) and nothing else; A3–A7 and A7e are log-only (P-169, P-171; thresholds dev3, P-177).
- `FACT` (`E8_scored_g2/analyze.py:175-178`): in G2, `open_midturn` and `two_layer` counted as detected when the
  **offline audit** saw a wrong move or turn error. Only `jam` required an online stop. G2 never had to continue
  after a fault, so offline detection was enough there. In a tour it is not: the controller must notice before the next
  operation. Still, in G2's two scored `two_layer` trials the F/T guard stopped the roll online, at 3.4° and 3.7°
  (τ_z 1.10 and 1.13 N·m; `E8_scored_g2/results/G2-7/two_layer_s3070{0,1}.json`).
- `FACT` (records): 38 clean turns (turn_dev3, turn_dev4, turn_pilot) fired `jam_stop` 0 times.
- `FACT` (D26 pilot, P-172): F1 (receiver miss) 2/2 blocked by A2/I1 before H4; F5 (A opens before B closes) 2/2
  flagged by A7e 0.044–0.057 s after support loss. Both were single handoffs without turns.

## 2. Proposed change to the executors (needed before any fault tour)

**R1 (`PROPOSAL`). Robot-signal stops; oracle audit only.** In `seq_tour.py` (and `tour.py` for regressions):

- The controller's decision after a turn uses `jam_stop` (robot side) plus the new rule R2. If either fired:
  SAFE_STOP with state `UNKNOWN` (a layer may be part-turned).
- The oracle (`ok_oracle`, G2 per-move checks) still runs, **audit only**. It records whether the controller's
  decision was right; it never changes control flow.
- An audit failure the controller did not see is recorded as a **missed detection**. The tour continues as the
  controller would. It is reported, never hidden.
- SAFE_STOP as HD §3: the holding arm keeps holding, the other retreats to its pre-grasp, everything is logged, no
  physics reset, no cube-state read, and the trial ends.
- Control-flow independence test (as G2's): perturbing all cube joint states must leave every controller decision
  and command bit-identical up to the first robot-signal difference. Run offline on a short plan before any fault
  tour.
- Effect on clean tours: none expected, since 0 of the 38 recorded clean turns fired `jam_stop` (`FACT`, §1). The 3c
  turns are re-checked when 3c finishes.

**R2 (`PROPOSAL`). B's aperture during a turn.** If B's gripper is commanded closed during the roll and B's measured
aperture leaves its loaded grip band, freeze the roll and stop as for `jam_stop`. This is robot state only (B's own
gripper joint). The band is calibrated from the clean turns already recorded (turn_dev3/4, turn_pilot, 3c), not from
fault runs. Without R2, a mid-turn release (TF4) has no online witness: τ_z then falls to friction level, which is
too close to noise to act on (HD §3 "limits", `INFERENCE`).

## 3. Fault conditions (all on controller targets or parameters, as F1–F5; no state edits)

One injected fault per tour, at a stated operation index **after at least one completed turn**, so that the fault
meets a cube whose state has already changed.

| ID | Fault | Where | Expected controller decision | Mainly tests |
|---|---|---|---|---|
| TF1 | Receiver miss **on the first attempt only** (B's gripper target stops at 70 mm, then nominal on the retry) | a B receive after a turn | A2/I1 fails → one retry from H1 succeeds → tour **continues to the end** | bounded **retry** and state continuity after a recovery |
| TF2 | Receiver miss on **both** attempts (F1 as in D26) | a B receive after a turn | A2/I1 fails twice → SAFE_STOP; A keeps the cube; state stays `KNOWN` (no layer moved) | bounded **stop**, retry limit |
| TF3 | B's turn grasp inserted deeper so its pads cross the layer boundary by 6 mm (G2's `two_layer`, `insertion_u` 0.025 m, `trials.py:248`) | a turn | `jam_stop` (τ_z or stall) → freeze, open → SAFE_STOP, `UNKNOWN` | online detection of a blocked turn. Expected from G2 (2/2 F/T stops at 3.4–3.7°); a miss inside a tour (other grasps and poses) is a **finding**, not a tuning target |
| TF4 | B opens mid-turn (G2's `open_midturn`) | a turn | R2 fires → SAFE_STOP, `UNKNOWN` | the new rule R2 |
| TF5 | A opens before B closes (F5 as in D26) | a handoff after a turn | A7e flags support loss within 0.2 s → drop suspected → SAFE_STOP, `UNKNOWN`, no retry | drop path (requires A7e **online** for this block; it is log-only today) |

Not included: world obstacles (G2's `jam` block) because that is a scene change inside a tour, and G2 already covered
it with 2/2 online stops. Also not included: replanning after a failure. HD §3 ends the Phase 4 trial when the state
is `UNKNOWN`, and a recovery that re-observes the cube is a G5 capability. G4 item 5 is met by "retry" (TF1) and "stop"
(TF2–TF5). Replanning around a dropped edge after a `KNOWN`-state stop (TF2) is possible, but would be a new
capability. Whether to add it is §6 question Q3.

## 4. Pass signals (`PROPOSAL`; stated before running)

Per fault tour:

1. **Decision:** the controller's decision is the expected one in §3, made from robot signals only. The audit
   confirms it. A missed or wrong detection fails the signal and is reported with its records.
2. **Bounded:** at most one retry per failure class per handoff, at most 3 per tour (HD §3). Every SAFE_STOP ends the
   trial within one phase duration of the decision.
3. **No hidden reset:** zero state writes after t0 (the existing audit), and the control-flow independence test (R1)
   passes.
4. **Holding:** after SAFE_STOP the holding arm still holds: no drop and no unsupported steps, except TF5 by design.
5. **State label:** `KNOWN` only when no layer can have moved (TF2), and then the oracle state equals the expected
   state at that operation. `UNKNOWN` whenever `jam_stop`, R2, A4, A5 or A7/A7e fired.
6. **TF1 only:** after the retry, the rest of the tour passes every clean-tour check: all turns pass the oracle and
   the G2 checks, the final state matches the expected state, no judged contact.

## 5. Size, seeds and compute (`INFERENCE`)

- **Development (fault code bring-up):** 1 tour per fault (5) on reserve seeds, each with a short plan: the first
  turn, then the fault 1–2 operations later. The stopped tours (TF2–TF5) end at the fault, about 0.5–1 h wall each.
  TF1 runs a short plan to the end, about 1 h. Total about 4–5 h, two in parallel.
- **Pilot block:** 2 tours per fault (10) on fresh seeds, with the same short plans but different sequences, about
  8–10 h at two in parallel. A positive result here sizes the fault block in the G4 pre-registration (step 5).
- **Seeds:** none are approved for this. P-180 approved 28128–28199 for **3c development** only. 28130–28199 are unused
  if 3c needs no more than its two tours. Proposal: approve 28130–28134 for fault development (one per fault, in TF
  order), and 28135–28144 for the fault pilot (2 per fault). Alternatively, take a separate block.

## 6. Decisions needed from the user

- **Q1.** Approve R1: robot-signal stops in the executors, with the oracle as audit only. Recommended. It is needed
  for item 5 in any case and changes nothing in clean tours.
- **Q2.** Approve R2 (B aperture during turns, online) and A7e online for TF5. Recommended. Without them, TF4 and TF5
  cannot pass on robot signals.
- **Q3.** Fault list TF1–TF5 as above, or add replanning after a `KNOWN`-state stop (larger scope)? Recommended: TF1–TF5,
  with no replanning in G4.
- **Q4.** Seeds as §5 (or another block).
- **Order:** start once 3c has finished and been reported, so `seq_tour.py` is not changed under running tours.
