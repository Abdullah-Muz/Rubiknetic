"""G3 Gymnasium environment around the residual hook (UNSCORED building block; P-146, P-148).

Each episode is ONE G2 trial of 3 U-family moves ("seq" kind, G2's own `trials.run_trial` with `two_arm.TwoArm`
bound to `G3TwoArm`), run in its OWN child process (one trial per process, as G2's runner; MuJoCo's passive-force
callback is process-global, P-130). The child blocks at every 20 Hz decision inside the residual window and sends the
actor observation over a local socket; `step(action)` sends the action back. Outside the window the trial runs on
its own (G2's schedule).

Reset stalls (2026-11-28): SB3's SubprocVecEnv steps all environments in lockstep, so a 2-3 min start sequence in
one environment's reset idled the others. In train mode the next `prefetch` (default 1) episodes' children are kept
launched ahead, in seed order; their start sequences run in the background and each waits at its first decision, so
reset is near-instant. A prefetched child whose start sequence has finished is screened while the current episode
runs: a void one is aborted at once (its process exits, freeing its memory) and the next seed is launched in its
place, so with prefetch 1 a void next start found during the episode is replaced in the background and reset still
falls through to a warm (or partly warm) start; its void_log entry is written only when reset reaches it, in seed
order, so void_log and episode_info["void_before"] are exactly as without prefetch. (prefetch K > 1 also covers a
void start that is screened only at reset, at K + 1 processes per environment; default 1 for memory: 8 environments
x (K + 1) children of ~0.5 GB.) Children are plain subprocesses (SubprocVecEnv workers are daemonic and may not use multiprocessing
children); one that is still in its start sequence when discarded (close) is killed. Episodes, seeds, seed order
and results are unchanged by this; only timing (and memory: one MuJoCo process per prefetched episode) changes.

Decisions implemented (P-148):
  - start conditions: G2's start draw, with every face's start misalignment overridden by U(-m, m), m ~ U(3, 6) deg,
    drawn from the episode seed; everything else as G2;
  - start screening: a start whose start sequence already fails G2's start rules (cubie penetration, judged contacts,
    pre-t0 limits) before arm B acts is VOID: aborted at the first decision, no transitions, the next seed is drawn;
  - 3 moves per episode, drawn uniformly from {U, U', U2} by the episode seed;
  - J7 residual bound +-1.5 deg (in the hook).

Observation: Dict(actor = the hook's 57-D vector, critic = 22-D privileged vector, see CRITIC_FIELDS). The actor
network must only read "actor" (asymmetric actor-critic, P-146 D3; experiments/G3_env/deps_probe/asym_ac.py).

Reward (PHASE_3_G3_ENV_SPEC.md §5.1, per decision k, over the physics interval after a_k):
  r = w_prog dP - w_slip dS - w_rot dTheta - w_drift dD - w_ft max(0, (tau_peak - 0.5)/0.5) - w_a |a|^2/6
      - w_da |a - a_prev|^2/24 + [terminal] R_end,   R_end = +5 if G2 passes the 3-move trial, else -5.
  Potentials are per move, relative to the move start (0 there); the change from the last decision of a move to its
  end (after the roll-back) is added at the next decision (or at the terminal step), so the shaping telescopes.

Termination: "train" mode terminates early (R_end = -5) when G2 failure is certain (spec §5.3 T3-T7: magnet step
missing, judged contact, cubie penetration > 0.5 mm, guard stop/latch, magnet tilt > 5 deg or a near-perpendicular
pair); edit-audit / numerical failures end the trial inside G2 and give a failing record. "eval" mode never stops early.
Harness exceptions are truncated, void episodes (T8). Not implemented yet: the wall-clock watchdog (T9).

Pilot-2 options (P-154; all OFF by default, so the default environment is pilot 1's; experiments/G3_env/PILOT2_CHANGES.md):
  - G2's per-move verdict: the hook computes G2's per-move ok_* flags as two_arm.run() does and sends them with every
    move-end snapshot; they are in the terminal info ("move_flags") in every mode, and at a natural end they are
    compared with G2's record (rec["per_move"]): a mismatch is a harness error (train: void, truncated; eval: flagged
    in info["harness_flag_mismatch"]).
  - per_move_verdict=True (D2): in train mode, a move that fails G2's per-move checks (g2_move_ok False: any ok_* flag,
    a guard stop or per-move core slip > 1 mm) ends the episode at once with R_end = -5; eval mode only records.
  - critic_context=True (D1, critic only): CONTEXT_FIELDS (9) appended to the critic vector; the actor is unchanged.
  - tail= (already present): what the residual does after the roll.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import traceback
from collections import deque
from multiprocessing.connection import Client, Listener
from pathlib import Path

import gymnasium as gym
import numpy as np
from gymnasium import spaces

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "residual"))
import residual_arm as RA  # noqa: E402

TR = RA.TR
MOVES = ("U", "U'", "U2")
PHI_STAR = {"U": -90.0, "U2": -180.0, "U'": 90.0}          # G2's nominal layer rotation (two_arm.py:826)
WEIGHTS = {"prog": 1.0, "slip": 0.5, "rot": 0.5, "drift": 0.5, "ft": 0.05, "a": 0.01, "da": 0.01, "end": 5.0}
MIS_RANGE = (3.0, 6.0)                                       # P-148: misalignment bound m ~ U(3, 6) deg per episode
N_MOVES = 3                                                  # P-148
FT_PEAK_IDX = sum(n for name, n in RA.OBS_FIELDS[:RA.OBS_FIELDS.index(("ft_peak_tz", 1))])
CRITIC_FIELDS = (("phi_frac", 1), ("remaining_frac", 1), ("drift", 1), ("slip_vec", 3), ("rot_vec", 3),
                 ("tip_force", 1), ("tool_torque", 1), ("pen", 2), ("contacts", 6), ("t0_offset", 1),
                 ("mis_bound", 1), ("tilt", 1))
CRITIC_DIM = sum(n for _, n in CRITIC_FIELDS)
# critic_context=True (pilot 2, P-154 D1): appended after CRITIC_FIELDS
CONTEXT_FIELDS = (("move_index", N_MOVES), ("decisions_left_frac", 1), ("trial_slip", 1), ("trial_rot", 1),
                  ("max_lattice_misalign", 1), ("earlier_moves", N_MOVES - 1))
CONTEXT_DIM = sum(n for _, n in CONTEXT_FIELDS)
_ABORT = "ABORT"


class VoidStart(Exception):
    """eval mode, explicit start seed: the start fails G2's start rules before arm B acts (P-148 screening)."""


class EpisodeAbort(Exception):
    """Raised inside the trial (child process) to stop it early (void start, or certain failure in train mode)."""


def _checks(arm) -> dict:
    st = arm.magnet_stats()
    acc = arm.acc
    start = arm.start
    start_reasons = (TR._contact_reasons("start", start.get("contacts", {}), cube_stand=False)
                     + TR._pre_t0_reasons(start))
    return {"start_reasons": start_reasons,
            "magnet_missing": st["steps_without_magnet_force"] > 0 or st["sim_steps"] != st["steps"],
            "contact": any(acc.get(k, 0) for k in ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand",
                                                  "robot_block", "cube_stand")),
            "pen": acc.get("pen_cubie", 0.0) > TR.PEN_MM,
            "guard": bool(arm._latched),
            "magnet_validity": st["max_near_tilt_deg"] > TR.MAGNET_TILT_MAX_DEG or st["near_perpendicular"] != 0}


class _ChildBridge(RA.ResidualPolicy):
    """Child side: blocks at every decision until the parent sends the action."""

    def __init__(self, conn, critic_context: bool = False):
        self.conn, self.move, self.critic_context = conn, None, critic_context

    def reset(self, move: str) -> None:
        self.move = move

    def __call__(self, obs):
        arm = RA._LAST[0]
        priv = arm.privileged_observation()
        if self.critic_context:                                   # privileged: critic only (P-154 D1)
            priv["sched"], priv["trial_ctx"] = arm.schedule_context(), arm.trial_context()
        self.conn.send(("obs", obs, priv, self.move, _checks(arm)))
        a = self.conn.recv()
        if isinstance(a, str) and a == _ABORT:
            raise EpisodeAbort()
        return a


def child_main(address: str, authkey_hex: str, spec_json: str, block: str) -> None:
    conn = Client(address, authkey=bytes.fromhex(authkey_hex))
    spec = json.loads(spec_json)
    try:
        rec, _ = RA.run_trial(spec["moves"], spec["seed"], _ChildBridge(conn, bool(spec.get("critic_context"))),
                              spec["overrides"], tail=spec.get("tail", "spec"),
                              trace=False, seed_block=block,
                              on_move_end=lambda arm, flags: conn.send(("move_end", arm.privileged_observation(),
                                                                        flags)),
                              fast_magnets=spec.get("fast_magnets"))
        conn.send(("done", rec))
    except EpisodeAbort:
        conn.send(("aborted", None))
    except Exception as e:  # noqa: BLE001  (T8: harness exception, a void episode)
        try:
            conn.send(("error", f"{type(e).__name__}: {e}\n{traceback.format_exc()}"))
        except Exception:  # noqa: BLE001  (the parent is gone)
            pass
    finally:
        conn.close()


class _Episode:
    """A trial in its own child process. A background thread accepts the connection at launch (the child's
    authenticated handshake waits for the accept, so a lazy accept would hold a prefetched child back) and then
    receives the child's FIRST message (sent when its start sequence is over), so a prefetched episode can be screened
    without blocking (`ready()`, `first()`). `recv()` returns that first message, then the following ones in order."""

    def __init__(self, spec: dict, block: str):
        self.spec = spec
        self.void: dict | None = None        # set by G3Env when screened void while queued (void_log entry sans seed)
        self.screened = False
        key = os.urandom(16)
        self.listener = Listener(family="AF_UNIX", authkey=key)
        self.log = tempfile.NamedTemporaryFile(prefix="g3child_", suffix=".log", delete=False)
        self.proc = subprocess.Popen(
            self._child_cmd(self.listener.address, key, spec, block),
            env={**os.environ, "OMP_NUM_THREADS": "1"}, stdout=subprocess.DEVNULL, stderr=self.log)
        self.conn = None
        self._acc_err = None
        self._first = None
        self._first_taken = False
        self._acc = threading.Thread(target=self._do_accept, daemon=True)
        self._acc.start()

    @staticmethod
    def _child_cmd(address: str, key: bytes, spec: dict, block: str) -> list:
        return [sys.executable, str(Path(__file__).resolve()), "--child", address, "--authkey", key.hex(),
                "--spec", json.dumps(spec), "--block", block]

    def _do_accept(self):
        try:
            self.conn = self.listener.accept()
        except Exception as e:  # noqa: BLE001  (listener closed before the child connected)
            self._acc_err = e
            return
        try:
            self._first = self.conn.recv()
        except (EOFError, OSError) as e:
            self._first = ("error", f"child connection lost: {e}; log {self.log.name}")

    def ready(self) -> bool:
        """The first message has arrived (or the child is gone): first() will not block."""
        return not self._acc.is_alive()

    def first(self):
        """The child's first message (blocks until it arrives)."""
        self._acc.join()
        if self.conn is None:
            return ("error", f"child connection lost: child did not connect: {self._acc_err}; log {self.log.name}")
        return self._first

    def recv(self):
        if not self._first_taken:
            self._first_taken = True
            return self.first()
        try:
            return self.conn.recv()
        except (EOFError, OSError) as e:
            return ("error", f"child connection lost: {e}; log {self.log.name}")

    def send(self, a) -> None:
        self._acc.join()
        if self.conn is None:
            raise OSError(f"child did not connect: {self._acc_err}")
        self.conn.send(a)

    def abort(self) -> None:
        """Non-blocking: tell a child waiting at its first decision to stop (it exits; stop() reaps it later)."""
        if self.ready() and self.conn is not None and self.proc.poll() is None:
            try:
                self.conn.send(_ABORT)
            except (OSError, EOFError):
                pass

    def stop(self) -> None:
        if self.proc.poll() is None:
            if self.ready() and self.conn is not None:
                # past its start sequence: it stops at its next decision (a queued or void one waits at its first)
                self.abort()
                try:
                    self.proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
            else:
                # still in its start sequence (a prefetched episode that is discarded): nothing in it is kept
                self.proc.kill()
                self.proc.wait()
        if self._acc.is_alive() and self.conn is None:
            # the child died before connecting: wake the accept so the thread ends (close() alone does not on Linux)
            try:
                self.listener._listener._socket.shutdown(socket.SHUT_RDWR)
            except (AttributeError, OSError):
                pass
        self._acc.join(timeout=5)        # with the child gone, a pending recv returns EOF
        self.close()

    def close(self) -> None:
        for x in (self.conn, self.listener):
            try:
                if x is not None:
                    x.close()
            except OSError:
                pass
        self.log.close()
        try:
            os.unlink(self.log.name)
        except OSError:
            pass


def ok_flags(d: dict) -> dict:
    return {k: bool(v) for k, v in d.items() if k.startswith("ok_")}


def flag_mismatches(hook_flags: list, per_move: list) -> list:
    """Differences between the hook's per-move flags and G2's record (rec["per_move"]); [] = consistent."""
    out = []
    if len(hook_flags) != len(per_move):
        out.append(f"moves: hook {len(hook_flags)}, record {len(per_move)}")
    for i, (h, pm) in enumerate(zip(hook_flags, per_move)):
        if h is None:
            out.append(f"move {i + 1}: no hook flags")
            continue
        if "error" in h:
            out.append(f"move {i + 1}: hook error {h['error']}")
            continue
        a, b = ok_flags(h), ok_flags(pm)
        if a != b:
            diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
            out.append(f"move {i + 1}: " + ", ".join(f"{k} hook {a.get(k)} record {b.get(k)}" for k in diff))
        rec_ok = bool(pm.get("ok_all") and pm.get("jam_stop") is None
                      and pm.get("core_slip_mm", 0.0) <= TR.MOVE_SLIP_MM)
        if bool(h.get("g2_move_ok")) != rec_ok:
            out.append(f"move {i + 1}: g2_move_ok hook {h.get('g2_move_ok')} record {rec_ok}")
    return out


class G3Env(gym.Env):
    """mode: "train" (early termination on certain failure) or "eval" (never early). seed_block: a key of
    RA.SEED_BLOCKS; start seeds are taken in order from `seeds` (an iterable) or, if None, from the block in order.
    Pilot-2 options (default off = pilot 1): per_move_verdict (train: a move failing G2's per-move checks ends the
    episode with -5; eval: recorded only), critic_context (CONTEXT_FIELDS appended to the critic vector).
    prefetch: train mode only, the number of upcoming episodes (not known to be void) kept launched ahead (default 1;
    0 = none; eval mode never prefetches). Each is one MuJoCo child process (~0.5 GB resident)."""

    metadata = {"render_modes": []}
    _episode_cls = None                  # tests may substitute a stub child class; None = this module's _Episode

    def __init__(self, mode: str = "train", seed_block: str = "dev", seeds=None, weights: dict | None = None,
                 max_void: int = 20, extra_overrides: dict | None = None, fast_magnets: bool | None = None,
                 tail: str = "spec", per_move_verdict: bool = False, critic_context: bool = False,
                 prefetch: int = 1):
        assert mode in ("train", "eval") and tail in RA.TAILS
        assert int(prefetch) >= 0
        self.tail = tail                                       # residual after the roll (P-154; "spec" = P-146 D2)
        self.per_move_verdict = bool(per_move_verdict)         # P-154 D2 (amends spec §5 reward/termination)
        self.critic_context = bool(critic_context)             # P-154 D1 (critic only)
        self.critic_dim = CRITIC_DIM + (CONTEXT_DIM if self.critic_context else 0)
        self.mode, self.block = mode, seed_block
        self.prefetch = int(prefetch) if mode == "train" else 0
        lo, hi = RA.SEED_BLOCKS[seed_block]
        self._seeds = iter(seeds if seeds is not None else range(lo, hi + 1))
        self.w = {**WEIGHTS, **(weights or {})}
        self.max_void = max_void
        self.extra_overrides = dict(extra_overrides or {})     # tests only (e.g. G2's jam block)
        self.fast_magnets = fast_magnets                       # None = RA.FAST_MAGNETS (P-148 (4); residual_arm)
        self.action_space = spaces.Box(-1.0, 1.0, (6,), np.float32)
        self.observation_space = spaces.Dict({
            "actor": spaces.Box(-RA.OBS_CLIP, RA.OBS_CLIP, (RA.OBS_DIM,), np.float32),
            "critic": spaces.Box(-np.inf, np.inf, (self.critic_dim,), np.float32)})
        self._cur: _Episode | None = None
        self._queue: deque[_Episode] = deque()                   # prefetched episodes, in seed order
        self._move_end: list = []
        self._move_flags: list = []                            # the hook's per-move G2 verdicts, this episode
        self.void_log: list[dict] = []
        self.episode_info: dict = {}

    # ---- episode setup ------------------------------------------------------------------------------------------------
    @staticmethod
    def episode_spec(seed: int) -> dict:
        """Start overrides and the move sequence of an episode, from its seed only (G3 streams [5, seed] and [6, seed])."""
        rng = np.random.default_rng([5, int(seed)])
        m = float(rng.uniform(*MIS_RANGE))
        mis = {f: float(rng.uniform(-m, m)) for f in ("U", "D", "F", "B", "L", "R")}
        moves = " ".join(np.random.default_rng([6, int(seed)]).choice(MOVES, size=N_MOVES).tolist())
        return {"seed": int(seed), "mis_bound_deg": m, "overrides": {"misalign_override": mis}, "moves": moves}

    def _spec_for(self, seed: int) -> dict:
        spec = self.episode_spec(seed)
        spec["overrides"].update(self.extra_overrides)
        if self.fast_magnets is not None:                      # the child's magnet callback (absent = RA default)
            spec["fast_magnets"] = bool(self.fast_magnets)
        if self.tail != "spec":                                # absent = "spec" (pilot 1 and earlier records)
            spec["tail"] = self.tail
        if self.critic_context:                                # absent = no context computed in the child
            spec["critic_context"] = True
        return spec

    def _launch(self, seed: int) -> _Episode:
        return (self._episode_cls or _Episode)(self._spec_for(seed), self.block)   # looked up at call time

    def _top_up(self) -> None:
        """Train mode: keep `prefetch` upcoming episodes not known to be void launched ahead, drawing seeds in order."""
        while self.prefetch and sum(ep.void is None for ep in self._queue) < self.prefetch:
            s = next(self._seeds, None)
            if s is None:
                return
            self._queue.append(self._launch(s))

    @staticmethod
    def _void_reason(msg) -> dict | None:
        """The void_log entry (without the seed) if an episode's first message makes it void, else None."""
        if msg[0] == "obs":
            reasons = msg[4]["start_reasons"]
            return {"why": "start screening", "detail": reasons} if reasons else None
        if msg[0] == "move_end":                                  # not a decision yet: reset decides
            return None
        return {"why": msg[0], "detail": str(msg[1])[:500]}        # ended before any decision: harness fault

    def _screen_queue(self) -> None:
        """Screen prefetched episodes whose start sequence is over. A void one is aborted now (its process exits) and
        replaced by the next seed; its void_log entry is written when reset reaches it (seed order unchanged)."""
        void = False
        for ep in self._queue:
            if not ep.screened and ep.ready():
                ep.screened = True
                ep.void = self._void_reason(ep.first())
                if ep.void is not None:
                    ep.abort()
                    void = True
        if void:
            self._top_up()

    def _stop_current(self) -> None:
        if self._cur is not None:
            self._cur.stop()
            self._cur = None

    def _recv_decision(self, ep: _Episode):
        """The next decision / end message; move-end snapshots in between are queued for the reward, their G2 per-move
        flags kept. train mode with per_move_verdict: a failing move returns ("move_fail", flags) at once."""
        while True:
            msg = ep.recv()
            if msg[0] == "move_end":
                self._move_end.append(msg[1])
                flags = msg[2] if len(msg) > 2 else None
                self._move_flags.append(flags)
                if (flags is not None and self.per_move_verdict and self.mode == "train"
                        and not flags.get("g2_move_ok", False)):
                    return ("move_fail", flags)
                continue
            return msg

    # ---- potentials and observations ------------------------------------------------------------------------------------
    def _potentials(self, priv: dict, move: str) -> dict:
        phi = self._unwrap(priv["layer_angle_deg"])
        star = PHI_STAR[move]
        return {"P": 1.0 - min(abs(star - phi) / abs(star), 2.0), "S": priv["core_slip_mm"] / 1.0,
                "R": priv["core_rot_deg"] / 2.0, "D": priv["drift_deg"] / 1.0, "phi": phi}

    def _unwrap(self, ang: float) -> float:
        prev = self._phi_raw
        if prev is None:
            self._phi = ang
        else:
            self._phi += (ang - prev + 180.0) % 360.0 - 180.0
        self._phi_raw = ang
        return self._phi

    def _context(self, priv: dict) -> list:
        """CONTEXT_FIELDS (critic only, P-154 D1), from the hook's schedule and trial totals and the per-move flags."""
        sc, tc = priv["sched"], priv["trial_ctx"]
        k = int(sc["move_index"])
        moves = self._spec["moves"].split()
        per = sc["decisions_per_move"]
        left = (sc["decisions_this_move"] - sc["decisions_done"]) + sum(per[m] for m in moves[k + 1:])
        total = sum(per[m] for m in moves)
        onehot = [float(i == k) for i in range(N_MOVES)]
        earlier = []
        for i in range(N_MOVES - 1):                      # +1 passed G2's per-move checks, -1 failed, 0 not yet
            f = self._move_flags[i] if i < min(k, len(self._move_flags)) else None
            earlier.append(0.0 if f is None else (1.0 if f.get("g2_move_ok") else -1.0))
        return [*onehot, left / total, tc["core_slip_total_mm"] / TR.TOTAL_SLIP_MM,
                tc["core_rot_total_deg"] / TR.TOTAL_ROT_DEG,
                tc["max_lattice_residual_deg"] / TR.RESIDUAL_END_MAX_DEG, *earlier]

    def _critic(self, priv: dict, pot: dict, move: str) -> np.ndarray:
        star = PHI_STAR[move]
        v = [pot["phi"] / abs(star), (star - pot["phi"]) / abs(star), priv["drift_deg"] / 1.0,
             *np.asarray(priv["core_slip_vec_mm"]) / 1.0, *np.asarray(priv["core_rot_vec_deg"]) / 2.0,
             priv["tip_force_N"] / 20.0, priv["tool_torque_Nm"] / 0.5,
             priv["pen_cubie_mm"] / 0.5, priv["pen_pad_mm"] / 0.5, *priv["contacts"],
             priv["t0_offset_mm"] / 3.0, (self._spec["mis_bound_deg"] - 4.5) / 1.5, priv["max_near_tilt_deg"] / 5.0]
        if self.critic_context:
            v += self._context(priv)
        out = np.asarray(v, np.float32)
        assert out.shape == (self.critic_dim,)
        return out

    def _shaping(self, p0: dict, p1: dict) -> float:
        w = self.w
        return (w["prog"] * (p1["P"] - p0["P"]) - w["slip"] * (p1["S"] - p0["S"]) - w["rot"] * (p1["R"] - p0["R"])
                - w["drift"] * (p1["D"] - p0["D"]))

    def _flush_move_ends(self) -> float:
        """Shaping from the last decision of each finished move to its end (after the roll-back)."""
        r = 0.0
        while self._move_end:
            priv = self._move_end.pop(0)
            p_end = self._potentials(priv, self._cur_move)
            r += self._shaping(self._last_pot, p_end)
            self._last_pot, self._cur_move, self._phi_raw = None, None, None
        return r

    # ---- Gymnasium API ------------------------------------------------------------------------------------------------
    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self._stop_current()
        explicit = (options or {}).get("start_seed")
        for _ in range(self.max_void + 1):
            if explicit is not None:
                ep = self._launch(explicit)
            else:
                ep = self._queue.popleft() if self._queue else self._launch(next(self._seeds))
                self._top_up()                                    # the next ones warm up while this one starts
            s, self._spec = ep.spec["seed"], ep.spec
            self._move_end, self._move_flags = [], []
            if getattr(ep, "void", None) is not None:             # screened void while it was queued
                self.void_log.append({"seed": s, **ep.void})
                ep.stop()
                continue
            msg = self._recv_decision(ep)
            if msg[0] != "obs":                                   # ended before any decision: harness fault
                self.void_log.append({"seed": s, "why": msg[0], "detail": str(msg[1])[:500]})
                ep.stop()
                if explicit is not None:
                    raise RuntimeError(f"start {s}: {msg}")
                continue
            _, obs, priv, move, checks = msg
            if checks["start_reasons"]:                           # P-148 screening: void start, no transitions
                self.void_log.append({"seed": s, "why": "start screening", "detail": checks["start_reasons"]})
                ep.stop()
                if explicit is not None:
                    raise VoidStart(f"start {s}: {checks['start_reasons']}")
                continue
            self._cur = ep
            self._cur_move, self._last_pot, self._phi_raw, self._phi = move, None, None, 0.0
            self._prev_a, self._n = np.zeros(6), 0
            pot = self._potentials(priv, move)
            self._last_pot = pot
            self.episode_info = {"seed": s, "moves": self._spec["moves"], "mis_bound_deg": self._spec["mis_bound_deg"],
                                 "void_before": len(self.void_log)}
            return {"actor": obs, "critic": self._critic(priv, pot, move)}, {"seed": s}
        raise RuntimeError(f"{self.max_void + 1} void starts in a row: {self.void_log[-3:]}")

    def step(self, action):
        a = np.clip(np.asarray(action, np.float64).reshape(6), -1.0, 1.0)
        pen_a = self.w["a"] * float(a @ a) / 6.0 + self.w["da"] * float((a - self._prev_a) @ (a - self._prev_a)) / 24.0
        self._prev_a = a
        self._n += 1
        if self._queue:
            self._screen_queue()
        self._cur.send(a)
        msg = self._recv_decision(self._cur)
        r = self._flush_move_ends() - pen_a
        if msg[0] == "obs":
            _, obs, priv, move, checks = msg
            if move != self._cur_move or self._last_pot is None:   # first decision of a new move
                self._cur_move, self._phi_raw, self._phi = move, None, 0.0
                self._last_pot = {"P": 0.0, "S": 0.0, "R": 0.0, "D": 0.0, "phi": 0.0}
            pot = self._potentials(priv, move)
            r += self._shaping(self._last_pot, pot)
            self._last_pot = pot
            tau = float(obs[FT_PEAK_IDX]) * TR.FT_STOP
            r -= self.w["ft"] * max(0.0, (tau - 0.5) / 0.5)
            critic = self._critic(priv, pot, move)
            if self.mode == "train":
                why = [k for k in ("magnet_missing", "contact", "pen", "guard", "magnet_validity") if checks[k]]
                if why:                                            # G2 failure is certain: terminate now
                    self._stop_current()
                    return ({"actor": obs, "critic": critic}, r - self.w["end"], True, False,
                            {**self.episode_info, "early_terminal": why, "decisions": self._n})
            return {"actor": obs, "critic": critic}, r, False, False, {}
        last = {"actor": np.zeros(RA.OBS_DIM, np.float32), "critic": np.zeros(self.critic_dim, np.float32)}
        if msg[0] == "move_fail":                                  # train, per_move_verdict: G2 failure is certain
            self._stop_current()
            bad = [k for k, v in msg[1].items() if k.startswith("ok_") and k != "ok_all" and not v]
            bad += ["guard stop"] if msg[1].get("guard_stop") else []
            bad += ["core slip"] if msg[1].get("core_slip_mm", 0.0) > TR.MOVE_SLIP_MM else []
            return last, r - self.w["end"], True, False, {
                **self.episode_info, "early_terminal": ["move_fail"], "decisions": self._n,
                "move_fail": {"move_index": len(self._move_flags), "move": msg[1].get("move"), "failed": bad},
                "move_flags": self._move_flags}
        if msg[0] == "done":
            rec = msg[1]
            self._stop_current()
            mism = flag_mismatches(self._move_flags, rec.get("per_move", []))
            trial = rec.get("trial") or {}
            info = {**self.episode_info, "g2_pass": bool(rec["pass"]), "fail_reasons": rec["fail_reasons"],
                    "decisions": self._n, "final_qpos_sha256": rec.get("final_qpos_sha256"),
                    "move_flags": self._move_flags, "g2_per_move": rec.get("per_move", []),
                    "g2_trial": {k: trial.get(k) for k in ("core_slip_total_mm", "core_rot_total_deg",
                                                          "residual_t0_deg", "residual_end_deg")},
                    "final_matches_oracle": rec.get("final_matches_oracle")}
            if mism:                                               # harness error: hook and G2 disagree
                self.void_log.append({"seed": self.episode_info.get("seed"), "why": "flag_mismatch", "detail": mism})
                if self.mode == "train":
                    return last, r, False, True, {**info, "void": "flag_mismatch", "harness_flag_mismatch": mism}
                info["harness_flag_mismatch"] = mism
            r += self.w["end"] if rec["pass"] else -self.w["end"]
            return last, r, True, False, info
        self._stop_current()
        self.void_log.append({"seed": self.episode_info.get("seed"), "why": msg[0], "detail": str(msg[1])[:500]})
        return last, r, False, True, {**self.episode_info, "void": msg[0], "decisions": self._n}

    def close(self):
        """Stops the current episode's child and every prefetched one (killed if still in its start sequence)."""
        eps = ([self._cur] if self._cur is not None else []) + list(self._queue)
        self._cur = None
        self._queue.clear()
        for ep in eps:
            try:
                ep.stop()
            except Exception:  # noqa: BLE001  (never leave a child behind)
                if ep.proc.poll() is None:
                    ep.proc.kill()
                    ep.proc.wait()


# ---- one episode from the command line (tests run it in a fresh process) ------------------------------------------------
def main() -> None:
    import argparse
    import json
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument("--child", help=argparse.SUPPRESS)
    ap.add_argument("--authkey", help=argparse.SUPPRESS)
    ap.add_argument("--spec", help=argparse.SUPPRESS)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--mode", choices=("train", "eval"), default="eval")
    ap.add_argument("--policy", choices=("zero", "random", "const"), default="zero")
    ap.add_argument("--const", default="0,0,0,0,0,0")
    ap.add_argument("--jam", action="store_true", help="G2's jam block (tests the guard termination)")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--block", default="dev", choices=sorted(RA.SEED_BLOCKS))
    ap.add_argument("--magnets", choices=("default", "original", "fast"), default="default",
                    help="G3TwoArm magnet callback (default: residual_arm.FAST_MAGNETS)")
    ap.add_argument("--tail", choices=RA.TAILS, default="spec")
    ap.add_argument("--per-move-verdict", action="store_true", help="pilot 2 (P-154 D2)")
    ap.add_argument("--critic-context", action="store_true", help="pilot 2 (P-154 D1)")
    a = ap.parse_args()
    if a.child:
        child_main(a.child, a.authkey, a.spec, a.block)
        return
    assert a.seed is not None and a.out is not None, "--seed and --out are required"
    env = G3Env(mode=a.mode, seed_block=a.block, extra_overrides={"jam_block": True} if a.jam else None,
                fast_magnets={"default": None, "original": False, "fast": True}[a.magnets], tail=a.tail,
                per_move_verdict=a.per_move_verdict, critic_context=a.critic_context)
    t0 = time.perf_counter()
    rng = np.random.default_rng([3, a.seed, 2])
    const = np.array([float(x) for x in a.const.split(",")])
    out = {"seed": a.seed, "mode": a.mode, "policy": a.policy, "rewards": [], "critic_first": None,
           "options": {"tail": a.tail, "per_move_verdict": a.per_move_verdict, "critic_context": a.critic_context},
           "critic": [] if a.critic_context else None}
    try:
        obs, info = env.reset(options={"start_seed": a.seed})
        out["critic_first"] = obs["critic"].tolist()
        done = False
        while not done:
            act = {"zero": np.zeros(6), "const": const, "random": rng.uniform(-1, 1, 6)}[a.policy]
            obs, r, term, trunc, info = env.step(act)
            out["rewards"].append(r)
            if a.critic_context:
                out["critic"].append(obs["critic"].tolist())
            done = term or trunc
        out.update({"terminated": term, "truncated": trunc, "info": info})
    except VoidStart as e:
        out["void_start"] = str(e)
    finally:
        env.close()
    out["episode_spec"] = env.episode_spec(a.seed)
    out["wall_s"] = time.perf_counter() - t0
    a.out.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out.get(k) for k in ("terminated", "truncated", "void_start", "wall_s")}, default=str))


if __name__ == "__main__":
    main()
