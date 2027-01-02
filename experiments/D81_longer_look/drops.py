"""D81: new deliberate drops while arm B's fingers stand at (or near) a cube's width. DEVELOPMENT; UNSCORED. Approved: P-319.

    python -B drops.py --flight S1 [--out out/drops]      one flight (MuJoCo), flown to the moment arm A lets go; there it is copied
                                                          (os.fork, one copy after another) and every copy gets another weakness of B's grip
    python -B drops.py --list

Only arm B's gripper COMMAND (a target width) or its force setting is changed, from the first step of the release on. Nothing is
written to the cube, the fingers' positions or any other state. What each result means: DROPS_RULES.md, written before the first run.
The robot program is this branch's, with the longer last look (A7D_FINGER_HORIZON_S).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
_s = importlib.util.spec_from_file_location("_d81_inject", REPO / "experiments/D45_drop_injection/inject.py")
inj = importlib.util.module_from_spec(_s)
_s.loader.exec_module(inj)                                             # its recorder, labels and hooks; its seeds and stages are not used

BATCH = "results/compiled/batch/"
FLIGHTS = {                                                            # seeds from the development pools only
    "S1": {"kind": "single", "seed": 29830, "short_mm": 0.0, "what": "single handover, normal grip (14 mm deep)"},
    "S2": {"kind": "single", "seed": 29831, "short_mm": 11.0, "what": "single handover, B grips 11 mm too short (3 mm deep)"},
    "S3": {"kind": "single", "seed": 29832, "short_mm": 12.0, "what": "single handover, B grips 12 mm too short (2 mm deep)"},
    "T1": {"kind": "tour", "seed": 28100, "plan": BATCH + "seq_178043.json", "k": 1, "what": "tour, first handover, B from above and below, after one turn"},
    "T2": {"kind": "tour", "seed": 28104, "plan": BATCH + "seq_178029.json", "k": 1, "what": "tour, first handover, B from above and below"},
    "T3": {"kind": "tour", "seed": 28102, "plan": BATCH + "seq_178054.json", "k": 1, "what": "tour, first handover, B from the sides"},
    "T4": {"kind": "tour", "seed": 28102, "plan": BATCH + "seq_178054.json", "k": 3, "what": "tour, third handover, B from above and below, after one turn"},
    "X0": {"kind": "single", "seed": 29849, "short_mm": 0.0, "what": "trial of the program only; no result", "copies": ["w57.5"]},
}
# wNN.N: B's fingers are commanded to this width (a cube is 57 mm wide). fNN: B's force setting in N (usual: 40)
COPIES = ["w56.0", "w56.5", "w57.0", "w57.5", "f10", "f5", "f2", "f0"]


class Recorder(inj.Audit):
    """D45's recorder; at the first step of the release the process is copied, and in a copy B's gripper gets its weakness."""

    def __init__(self, spec, copies, save):
        super().__init__(spec)
        self.copies, self.save, self.copy, self.forked, self.target = list(copies), save, "clean", False, None

    def before(self, arm) -> None:
        super().before(arm)
        ph = self.h.phase if self.h is not None else "pre"
        if not self.forked and ph == self.spec["phases"]["release"]:
            self.forked = True
            for name in self.copies:
                sys.stdout.flush()
                pid = os.fork()
                if pid == 0:
                    self.copy = name
                    self.weaken(arm, name)
                    break
                code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
                print(f"copy {name}: ended with {code}", flush=True)
                if code != 0:
                    os._exit(code if code > 0 else 4)
        if self.target is not None:
            arm.d.ctrl[arm.gB] = self.target
        if self.copy != "clean" and self.forked and ph == "HOLD":                    # single handover: the rest shows nothing more
            raise inj.StopTrial("end of the copy")

    def weaken(self, arm, name) -> None:
        if name[0] == "w":
            self.target = self.h.mon.angle_for_aperture(float(name[1:]) / 1000.0)
            self.hook_log = {"t": float(arm.d.time), "B_target_width_mm": float(name[1:]), "B_target_rad": float(self.target)}
        else:
            self.TA.TU.set_grip(arm.m, self.LY.calib(), "B_gripper", float(name[1:]))
            self.hook_log = {"t": float(arm.d.time), "B_force_setting_N": float(name[1:]), "forcerange": [float(x) for x in arm.m.actuator_forcerange[arm.gB]]}


def spec_of(f: dict) -> dict:
    k = f.get("k", 1)
    return {"phases": inj._phase_names("E" if f["kind"] == "tour" else "C0", k), "hook": None, "k": k}


def fly(name: str, out: Path) -> int:
    f = FLIGHTS[name]
    out.mkdir(parents=True, exist_ok=True)
    rec_, t0, rec, stop = Recorder(spec_of(f), f.get("copies", COPIES), None), time.perf_counter(), {}, None
    if f["kind"] == "tour":
        P = inj._import("seq_tour", inj.D28)
        HO, TA, TR = P.HO, P.TA, P.TR
        assert P.A7D_FINGERS is True and P.AIM is True and P.A7D_FINGER_HORIZON_S == 1.2
        P.FAULT, P.FAULT_OP, P.SCORED_SEEDS = None, None, frozenset()
        run = lambda: P.run(f["seed"], "c1", str(inj.D28 / f["plan"]), f["k"])        # noqa: E731
    else:
        HO = inj._import("handoff", inj.D26)
        TA, TR, HO.RETURN = HO.TA, HO.TR, False
        if f["short_mm"]:
            HO.F2_SHORT_M = f["short_mm"] / 1000.0
        run = lambda: HO.run(f["seed"], "F2" if f["short_mm"] else None, "c1")        # noqa: E731
    inj.install_hooks(HO, TA, rec_, HO.LY)
    me = os.getpid()
    try:
        rec = run()
    except inj.StopTrial as e:
        stop = str(e)
    except Exception as e:  # noqa: BLE001
        rec = {"program_error": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-2500:]}"}
    try:
        sig = rec_.h.mon.export() if rec_.h is not None else {}
        meta = {"flight": name, **f, "copy": rec_.copy, "change": rec_.hook_log, "stop": stop, "phases": rec_.spec["phases"], "program_error": rec.get("program_error"),
                "A7d_log": rec.get("A7d_log"), "safe_stop": rec.get("safe_stop"), "harness_error": rec.get("harness_error"), "numerical_failures": rec.get("numerical_failures"),
                "violations": [str(x) for x in (getattr(rec_.arm.sim, "violations", None) or [])][:5] if rec_.arm is not None else None, "phase_names": rec_.phase_names, "wall_s": time.perf_counter() - t0}
        tmp = out / f".{name}_{rec_.copy}.npz"
        np.savez_compressed(tmp, rows=np.array(rec_.rows), **{f"sig|{k}": v for k, v in sig.items()})
        os.replace(tmp, out / f"{name}_{rec_.copy}.npz")
        (out / f"{name}_{rec_.copy}.json").write_text(json.dumps(meta, indent=1, default=inj._json_default), encoding="utf-8")
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        code = 7
    else:
        code = 5 if meta["program_error"] or meta["harness_error"] or not rec_.forked else 0
        if code:
            print(name, rec_.copy, "PROGRAM ERROR or no release:", str(meta["program_error"] or meta["harness_error"])[:1500], flush=True)
    sys.stdout.flush()
    sys.stderr.flush()
    if rec_.copy != "clean":
        os._exit(code)
    assert os.getpid() == me
    print(f"{name}: flown, {len(f.get('copies', COPIES))} copies, {time.perf_counter() - t0:.0f} s, exit {code}", flush=True)
    return code


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true")
    g.add_argument("--flight", choices=list(FLIGHTS))
    ap.add_argument("--out", default=str(HERE / "out/drops"))
    a = ap.parse_args()
    if a.list:
        print(*[f"{n}: {f['what']}; seed {f['seed']}" for n, f in FLIGHTS.items()], sep="\n")
        sys.exit(0)
    sys.exit(fly(a.flight, Path(a.out)))
