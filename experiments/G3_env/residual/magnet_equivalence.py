"""G3 magnet callback equivalence and speed (UNSCORED; development seeds 29900-29999 only; P-148 (4)).

Compares g3_magnets.FastApply (D25 "tuned") with the original MagnetSystem.apply in the G3 two-arm scene.

Modes (WSL, from the repository root, one simulation per process; OMP_NUM_THREADS=1):
  shadow  --seed S   A. per-call force equivalence on the states of a real G3 episode (G3Env.episode_spec(S): 3 moves,
                        P-148 misalignment; zero residual). The ORIGINAL callback drives the simulation; at every call
                        a shadow MagnetSystem (same model, magnets and tables, its own neighbour list and stats) wrapped
                        by FastApply evaluates the same MjData state; its generalized force (the mj_applyFT buffer, nv
                        values) and its stats dict are compared with the original's, then d.qfrc_passive is restored
                        exactly, so the trajectory is the original's.
                     B. then 300 large random cube poses (random layer turns, up to 3 deg cubie tilts; neighbour list
                        rebuilt almost every call) and 300 small steps on the same two-arm model (D25's pose generator),
                        two fresh MagnetSystems, original vs FastApply, bit for bit.
  episode --seed S --magnets original|fast|g2
                     one episode of G3Env.episode_spec(S) through residual_arm.run_trial with the zero residual
                     (g2 = plain G2, policy None); writes G2's verdict, metrics, magnet counters, final hash, timing.
  bench   --seed S [--block 300 --rounds 5]
                     after TwoArm's start sequence (G3TwoArm, zero residual), alternating blocks of control steps
                     with the original and the fast callback (switched behind TwoArm's P-130 counter; the two are
                     bit-identical, so switching does not change the trajectory). Full-step and callback-only times.
Outputs: results/magnet/<mode>_s<seed>[_<magnets>].json"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import residual_arm as RA  # noqa: E402
import g3_magnets as GM  # noqa: E402

TR, TA = RA.TR, RA.TA
H = TA.H
OUT = HERE / "results" / "magnet"


def episode_spec(seed: int) -> dict:
    sys.path.insert(0, str(REPO / "experiments" / "G3_env" / "env"))
    import g3_env as E
    return E.G3Env.episode_spec(seed)


def env_info() -> dict:
    import mujoco
    import scipy
    return {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "mujoco": mujoco.__version__, "machine": platform.machine(), "node_cpu_count": __import__("os").cpu_count(),
            "loadavg": list(__import__("os").getloadavg()), "fast_magnets_default": RA.FAST_MAGNETS,
            "residual_arm": RA.__file__, "g3_magnets": GM.__file__, "magnets": GM.MG.__file__}


class Cmp:
    """Running bit-level comparison of two float arrays."""

    def __init__(self):
        self.n = self.n_eq = self.calls = self.calls_eq = 0
        self.max_abs = self.max_rel = 0.0
        self.max_ref = 0.0

    def add(self, a: np.ndarray, b: np.ndarray) -> None:
        a, b = np.asarray(a, float).ravel(), np.asarray(b, float).ravel()
        eq = a == b
        self.n += a.size
        self.n_eq += int(eq.sum())
        self.calls += 1
        self.calls_eq += int(eq.all())
        d = np.abs(a - b)
        self.max_abs = max(self.max_abs, float(d.max(initial=0.0)))
        rel = d / np.maximum(np.maximum(np.abs(a), np.abs(b)), 1e-300)
        self.max_rel = max(self.max_rel, float(rel.max(initial=0.0)))
        self.max_ref = max(self.max_ref, float(np.abs(b).max(initial=0.0)))

    def out(self) -> dict:
        return {"values": self.n, "values_bit_equal": self.n_eq, "calls": self.calls, "calls_bit_equal": self.calls_eq,
                "max_abs_diff": self.max_abs, "max_rel_diff": self.max_rel, "max_abs_reference": self.max_ref,
                "all_bit_identical": self.n == self.n_eq}


# ---- A + B -------------------------------------------------------------------------------------------------------------
def shadow(seed: int) -> dict:
    from rubiknetic.cube_physics.magnets import MagnetSystem
    spec = episode_spec(seed)
    install_orig = H.install_magnets
    st = {"qfrc": Cmp(), "stats_equal_calls": 0, "stats_unequal_calls": 0, "first_stats_mismatch": None}
    ctx = {}

    def install(m, p):
        ms = install_orig(m, p)                                   # G2's own system, installed, drives the sim
        sh = MagnetSystem(m, p.pitch, p.gap, ms.mp, tables=ms.spline)   # same layout, tables; own list and stats
        fa = GM.FastApply(sh)
        orig_apply = ms.apply                                     # the bound MagnetSystem.apply

        def dual(model, d):
            orig_apply(model, d)
            keep = d.qfrc_passive.copy()
            fa.apply(model, d)                                    # writes sh._buf, adds to qfrc_passive ...
            d.qfrc_passive[:] = keep                              # ... which is restored exactly
            st["qfrc"].add(sh._buf, ms._buf)
            if sh.stats == ms.stats:
                st["stats_equal_calls"] += 1
            else:
                st["stats_unequal_calls"] += 1
                if st["first_stats_mismatch"] is None:
                    st["first_stats_mismatch"] = {"orig": dict(ms.stats), "fast": dict(sh.stats)}
        ms.apply = dual
        ctx.update(m=m, p=p, ms=ms, sh=sh)
        return ms
    H.install_magnets = install
    t0 = time.perf_counter()
    try:
        rec, arm = RA.run_trial(spec["moves"], seed, RA.ZeroResidual(), spec["overrides"], trace=False,
                                fast_magnets=False)
    finally:
        H.install_magnets = install_orig
    res = {"mode": "shadow", "seed": seed, "spec": spec, "wall_s": time.perf_counter() - t0,
           "trajectory": {"pass": rec["pass"], "fail_reasons": rec["fail_reasons"],
                          "final_qpos_sha256": rec["final_qpos_sha256"], "magnets": rec["trial"]["magnets"],
                          "magnet_callback": rec["g3"]["magnet_callback"]},
           "per_call": {"qfrc_generalized_force": st["qfrc"].out(), "stats_equal_calls": st["stats_equal_calls"],
                        "stats_unequal_calls": st["stats_unequal_calls"],
                        "first_stats_mismatch": st["first_stats_mismatch"],
                        "final_stats_orig": dict(ctx["ms"].stats), "final_stats_fast": dict(ctx["sh"].stats)}}
    res["poses"] = poses(ctx["m"], ctx["p"], ctx["ms"])
    return res


def poses(m, p, ms_ref) -> dict:
    import mujoco
    from rubiknetic.cube_physics.magnets import MagnetSystem
    sys.path.insert(0, str(REPO / "experiments" / "D25_magnet_speedup"))
    import equivalence as D25E                                    # D25's pose generator (random_layer_pose)
    mujoco.set_mjcb_passive(None)
    out = {}
    for name, big, rseed in (("big", True, 29903), ("small_steps", False, 29904)):
        rng = np.random.default_rng(rseed)
        dA, dB = mujoco.MjData(m), mujoco.MjData(m)
        msA = MagnetSystem(m, p.pitch, p.gap, ms_ref.mp, tables=ms_ref.spline)
        msB = MagnetSystem(m, p.pitch, p.gap, ms_ref.mp, tables=ms_ref.spline)
        fa = GM.FastApply(msB)
        cq, stats_eq, base = Cmp(), True, None
        for _ in range(300):
            D25E.random_layer_pose(m, dA, rng, big, base)
            if not big:
                base = dA.qpos.copy()
            dA.qfrc_passive[:] = 0.0
            msA.apply(m, dA)
            dB.qpos[:] = dA.qpos
            mujoco.mj_kinematics(m, dB)
            mujoco.mj_comPos(m, dB)
            dB.qfrc_passive[:] = 0.0
            fa.apply(m, dB)
            cq.add(dB.qfrc_passive, dA.qfrc_passive)
            stats_eq &= msB.stats == msA.stats
        out[name] = {"qfrc": cq.out(), "stats_equal": bool(stats_eq), "stats": dict(msA.stats)}
    return out


# ---- episodes -------------------------------------------------------------------------------------------------------
def episode(seed: int, magnets: str) -> dict:
    spec = episode_spec(seed)
    pol = None if magnets == "g2" else RA.ZeroResidual()
    t0, c0 = time.perf_counter(), time.process_time()
    rec, arm = RA.run_trial(spec["moves"], seed, pol, spec["overrides"], trace=False,
                            fast_magnets={"original": False, "fast": True, "g2": None}[magnets])
    wall, cpu = time.perf_counter() - t0, time.process_time() - c0
    mag = rec["trial"]["magnets"]
    keep = ("pass", "fail_reasons", "final_qpos_sha256", "t0_solved", "final_matches_oracle", "sim_time_s",
            "audit_violations", "numerical_failures", "aborted")
    out = {"mode": "episode", "seed": seed, "magnets": magnets, "spec": spec,
           **{k: rec.get(k) for k in keep}, "trial": rec["trial"], "per_move": rec["per_move"],
           "start": rec["start"], "approach": rec["approach"], "wall_s_process": wall, "cpu_s_process": cpu,
           "wall_s_trial": rec["wall_s"], "sim_steps": mag["sim_steps"],
           "sim_steps_per_s": mag["sim_steps"] / rec["wall_s"], "sim_steps_per_cpu_s": mag["sim_steps"] / cpu}
    if "g3" in rec:
        out["g3"] = rec["g3"]
        out["decisions"] = sum(mv["n_calls"] for mv in rec["g3"]["moves"])
        out["decisions_per_s"] = out["decisions"] / rec["wall_s"]
    out["record_sha256"] = hashlib.sha256(json.dumps({k: v for k, v in rec.items()
                                                      if k not in ("wall_s", "g3", "g3_cli")},
                                                     sort_keys=True, default=str).encode()).hexdigest()
    return out


# ---- bench ----------------------------------------------------------------------------------------------------------
def bench(seed: int, block: int, rounds: int) -> dict:
    spec = episode_spec(seed)
    install_orig = H.install_magnets
    cur, ctx = {}, {}

    def install(m, p):
        ms = install_orig(m, p)
        fa = GM.FastApply(ms)
        impl = {"original": ms.apply, "fast": fa.apply}
        acc = {k: 0.0 for k in impl}

        def switch(model, d):
            t = time.perf_counter()
            impl[cur["k"]](model, d)
            acc[cur["k"]] += time.perf_counter() - t
        cur["k"] = "original"
        ms.apply = switch
        ctx.update(ms=ms, acc=acc)
        return ms
    start = TR.start_draw(seed)
    start["misalign_deg"] = {**start["misalign_deg"], **spec["overrides"]["misalign_override"]}
    TR.configure(spec["overrides"], start)
    H.install_magnets = install
    try:
        r = RA.G3TwoArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=RA.RunConfig(RA.ZeroResidual(), seed, trace=False,
                                                                              fast_magnets=False))
    finally:
        H.install_magnets = install_orig
    rows = []
    try:
        r.ctrl_step(200)                                          # warm-up
        for k in range(rounds):
            for name in (("original", "fast") if k % 2 == 0 else ("fast", "original")):
                cur["k"] = name
                a0 = ctx["acc"][name]
                t = time.perf_counter()
                r.ctrl_step(block)
                rows.append({"round": k, "callback": name, "step_us": (time.perf_counter() - t) / block * 1e6,
                             "callback_us": (ctx["acc"][name] - a0) / block * 1e6})
    finally:
        TR.MagnetSystem.uninstall()
    med = {n: {f: float(np.median([x[f] for x in rows if x["callback"] == n])) for f in ("step_us", "callback_us")}
           for n in ("original", "fast")}
    return {"mode": "bench", "seed": seed, "block": block, "rounds": rounds, "rows": rows, "median": med,
            "speedup_step": med["original"]["step_us"] / med["fast"]["step_us"],
            "speedup_callback": med["original"]["callback_us"] / med["fast"]["callback_us"],
            "magnet_stats": r.magnet_stats()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("shadow", "episode", "bench"))
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--magnets", choices=("original", "fast", "g2"), default="fast")
    ap.add_argument("--block", type=int, default=300)
    ap.add_argument("--rounds", type=int, default=6)
    a = ap.parse_args()
    RA.check_seed(a.seed, "dev")                                  # 29900-29999 only
    info = env_info()
    if a.mode == "shadow":
        res = shadow(a.seed)
        name = f"shadow_s{a.seed}"
    elif a.mode == "episode":
        res = episode(a.seed, a.magnets)
        name = f"episode_s{a.seed}_{a.magnets}"
    else:
        res = bench(a.seed, a.block, a.rounds)
        name = f"bench_s{a.seed}"
    res["env"] = info
    res["env"]["loadavg_end"] = list(__import__("os").getloadavg())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(res, indent=1, default=str))
    brief = {k: res.get(k) for k in ("pass", "fail_reasons", "final_qpos_sha256", "wall_s_trial", "sim_steps_per_s",
                                     "decisions_per_s", "median", "speedup_step", "speedup_callback")}
    if a.mode == "shadow":
        brief = {"per_call": res["per_call"]["qfrc_generalized_force"], "stats_unequal": res["per_call"]
                 ["stats_unequal_calls"], "poses": {k: v["qfrc"]["all_bit_identical"] for k, v in res["poses"].items()},
                 "trajectory": res["trajectory"]}
    print("MAGNET_DONE", name, json.dumps(brief, default=str))


if __name__ == "__main__":
    main()
