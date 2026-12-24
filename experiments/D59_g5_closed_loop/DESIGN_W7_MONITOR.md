# D59, item W-7: monitor changes for the closed loop (design note, written before the code)

2026-12-22. DEVELOPMENT; UNSCORED. No simulation or render. Plan: v2.1 §2.3 (monitor, slip flag), §2.4, §7.2 (3) and (5); decisions G5-6,
G5-10. D54 itself (`src/rubiknetic/g5_motion/monitor.py`, `schedule.py`) is not edited, so its committed results stay reproducible.

## What will be built (new files in this folder; D54 is imported)

| Part | Job |
|---|---|
| `camera_start.py` | start belief from the logged first reading. No argument for a declared start; an UNKNOWN reading gives no schedule |
| `slip_interface.py` | the interface of the slip detector (below) and an adapter for the step-18 `perception/slip.py` |
| `loop_monitor.py` | D54 rules M1-M6 with the exception off, plus the slip rule with the handoff ban; `AlwaysStop` and `AlwaysContinue` |

## Interface of the slip detector

```
new_grasp(grasp: int, holder: str) -> None      called when a grasp starts; the detector forgets its reference
step(point) -> "OK" | "SLIP" | "UNKNOWN"        one call per check point, in order
```

- `SLIP`: the cube has moved in the gripper by more than the flag limits since the reference of THIS grasp, seen in THIS point's images.
- `OK`: measured, and below both limits. `UNKNOWN`: not measured, no valid pose, or this point only set the reference.
- `point` holds the grasp number, holder, commanded gripper pose, the images' hashes and the camera pose of the cube. No simulator value.
- The detector judges single steps only. Pending flags, confirmation, the handoff ban and the stop belong to the monitor.

## Slip rule (plan §2.3)

1. First `SLIP` in a grasp: a flag is pending. A handoff or regrasp is forbidden.
2. Next check point in the same grasp: `SLIP` from other images confirms it (SAFE_STOP, named). Anything else ends in SAFE_STOP with state
   UNKNOWN.
3. A handoff asked for while a flag is pending: SAFE_STOP. A new grasp never clears a flag.

`INFERENCE`: read literally, the plan stops the tour after EVERY flag, confirmed or not ("confirmed ... or the tour ends in SAFE_STOP").
This is built as the default. An option `ok_clears_flag` lets an `OK` from other images clear it; it is off and needs a decision.

## Tests that decide whether it is done

- A false declared start in the plan's meta data changes no schedule, belief or decision. A different first reading changes all three.
- The exception cannot be switched on: the constructor refuses such a configuration.
- Every slip sequence of length up to 5 over OK / SLIP / UNKNOWN with a handoff at any place: never a handoff with a pending flag, and no
  way from a pending flag back to CONTINUE.
- Same images are no confirmation.
- In the made-up S8b run of W-12: the D54 monitor passes the lines, `AlwaysStop` and `AlwaysContinue` fail.
- For the committed compiled plans: is there a check point in the same grasp after every point where a flag can appear? Counted and reported.

## Already known

- `FACT`: `build_schedule(plan, start_belief=SOLVED)` uses a solved start if none is given. This is the default that must not be reached.
- `FACT`: D54 checks "O-points" only. After a turn the next one can already lie in another grasp, so rule 2 may need an extra check point.
- `FACT`: step 18 on this branch already has `perception/slip.py`, which mixes the single-step test with a pending rule of its own.

## Outcome (2026-12-23)

- `FACT` (static count, `results/confirm_points.json`, eight compiled plans): 56 of 141 check points in arm A's grasps where a flag can appear
  have no later O-point in the same grasp; 8 of them are the last point of the tour. Extra points cover the other 48.
  *Revision 7 (2026-12-24):* a carry begins a new reference, so the counts are now 48 of 104, 8 and 40; the file was made again.
- Added during the work: rule S4. A flag at the last check point cannot be settled and ends in SAFE_STOP. Without it the tour would have
  ended as CONFIRMED with a flag pending.
- **Known limit, kept from D54 and shown by a test:** a partly read state that fits no single wrong turn counts as an abstention, so the next
  turn is not blocked if the belief was confirmed before.
