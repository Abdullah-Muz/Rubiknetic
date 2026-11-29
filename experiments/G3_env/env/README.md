# G3 environment (UNSCORED building block; P-146, P-148)

`g3_env.py`: a Gymnasium environment around the residual hook (`../residual/residual_arm.py`).
- **One episode = one G2 trial of 3 U-family moves** (P-148). G2's own trial code runs in its own child process (one trial per process);
  at every 20 Hz decision inside the residual window it blocks and sends the actor observation to `step()`. In train
  mode the next episode's child is prefetched (its start sequence runs in the background), so resets do not stall
  SB3's lockstep SubprocVecEnv.
- **Starts:** G2's start draw with every face's misalignment overridden by U(−m, m), m ~ U(3, 6)° (P-148), from the
  episode seed. Starts that already fail G2's start rules before arm B acts are void and redrawn (P-148).
- **Observation:** `Dict(actor = 57-D robot-side vector, critic = 22-D privileged vector)`. The actor must only read
  `"actor"` (asymmetric actor-critic, P-146 D3).
- **Critic fields (22, a subset of the spec's 29):** layer angle and remaining turn (unwrapped), drift, core slip and
  rotation vectors, fingertip normal force and torque on the layer, cubie and pad penetration, six contact flags,
  the t0 offset, the episode's misalignment bound, and the magnet tilt. Not yet included: layer rate, the t0 offset
  vector, the other stress parameters (not varied under P-148).
- **Reward and termination:** `PHASE_3_G3_ENV_SPEC.md` §5.1 / §5.3 (weights are placeholders until the pilots).
  Train mode terminates early on certain G2 failure (T3–T7); eval mode never does. The wall-clock watchdog (T9) is
  not implemented yet.
- **Seeds:** `residual_arm.SEED_BLOCKS` (dev 29900–29999; G4 keeps 29800–29899).

**First episode (2026-11-28, seed 29900, zero residual, eval):** moves U U2 U′, 215 decisions, G2 PASS, return
6.86, 368 s wall on a moderately loaded machine.

Run one episode: `~/.venvs/rubiknetic/bin/python experiments/G3_env/env/g3_env.py --seed 29900 --mode eval --policy zero --out ep.json`.
Tests: `tests/test_g3_env.py` (fast tests always; `G3_SLOW=1` for the episode tests).
