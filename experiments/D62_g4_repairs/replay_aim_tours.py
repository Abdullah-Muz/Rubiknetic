"""D62, aiming step 3 (P-260, page DESIGN_AIM_V3.md): everything that needs MuJoCo (DEVELOPMENT; UNSCORED). Started by aim3_launch.py only.

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot;
it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

  plan  --number N --code CODE --out DIR      one plan with round 3's compiler and settings, no simulation step
  gaps  --number N --code CODE --out DIR      can arm A's hand reach every turned target, and the real gaps (method of aim_geometry.py), no simulation step
  trial --code CODE --out DIR                 the start of a known tour of round 3 without angle: main line and copy must equal the record bit for bit
  tour  --number N --code CODE --out DIR      one whole tour with the angle at every half turn that counts; at each of them a copy without the angle
  dry   --code CODE                           every input, without MuJoCo
  load  --code CODE                           loads the real tour program; a simulation step raises an error

"replay" stands in the name so that the other launchers of this project recognise the program. A copy is a copy of the whole process (os.fork). It begins after arm A's way to the receive (T1), before A moves in (R1), when
A is empty and B holds the cube, and ends after the next handoff or with the tour. The main line knows nothing of it.
Files named SEALED hold the twist; only aim3_read.py opens them. This program prints names and times, never a value.
Exit codes: 0 done; 2 refused; 3 no plan, reach or gap: another number takes the place; 4 a copy was killed from outside; 5 program error, or not equal to the record; 6 main line and copy disturb each other; 7 a file could not be saved.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import aim3_table as T3  # noqa: E402
import aim_hand  # noqa: E402
import aim_replay as A  # noqa: E402
import press_files as F  # noqa: E402
import press_replay as J  # noqa: E402

DONE, REFUSED, OTHER, KILLED, BROKEN, DISTURBED, NOT_SAVED = 0, 2, 3, 4, 5, 6, 7
WITHOUT = "without"
MAIN = "SEALED_tour"


def state_of(h) -> str:
    """Checksum of the simulation's state and of how much has been written down. Equal before and after a copy, and equal at the start of both."""
    s = hashlib.sha256()
    for n in ("qpos", "qvel", "act", "ctrl", "qacc_warmstart", "time"):
        v = getattr(h.d, n, None)
        if v is not None:
            s.update(n.encode() + np.asarray(v, float).tobytes())
    s.update(json.dumps([len(h.trace), len(h.mon.online)]).encode())
    return s.hexdigest()


class Flight(A.Director):
    """Stands in the tour as ``AIM``. Main line: the hand is turned at every receive of the table. Copy: not at its own receive, and it ends after the next handoff."""

    def __init__(self, rows: list, folder: Path, about: dict, trial=None, **kw):
        super().__init__(rows, [], None, folder, about, **kw)
        self.trial, self.marks, self.copies = trial, {}, {}

    def hand(self, k, p, R, centre) -> tuple:
        """The controller's part: the planned hand pose, in the main line turned by the fixed angle of this receive."""
        if self.role == "branch" or k not in self.rows:
            return p, R
        return aim_hand.turned(p, R, centre, self.rows[k]["hand_deg"])

    def before_receive(self, k) -> None:
        h = self.h
        if self.role == "branch" or k not in self.rows:
            return
        row, cell = self.rows[k], "zero" if self.trial else WITHOUT
        if self.trial and not self.trial(h, row["tag"], self.places):
            print(f"the trial is NOT equal to its record before receive {k}", flush=True)
            self.leave(BROKEN)
        mark, me = state_of(h), os.getpid()
        self.marks[row["tag"]] = mark
        sys.stdout.flush()
        sys.stderr.flush()
        t0 = time.perf_counter()
        pid = self.fork()
        if pid == 0:
            A.die_with(me)
            self.role = "branch"
            self.identity[row["tag"]] = {"same": state_of(h) == mark, "what": "the copy starts in the state of the main line", "state": mark}
            self.now = {"k": k, "tag": row["tag"], "cell": cell, "hand_deg": [0.0, 0.0, 0.0], "t0": float(h.d.time), "row0": len(h.trace), "first": len(self.places[0]) - 1, "online0": len(h.mon.online), "wall0": time.perf_counter()}
            return
        code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
        if code != DONE:
            print(f"copy {row['tag']}: ended with {code}; nothing further is simulated", flush=True)
            self.leave(KILLED if code < 0 else code)
        if state_of(h) != mark:
            print(f"copy {row['tag']}: the main line is not in the state it had before", flush=True)
            self.leave(DISTURBED)
        self.copies[row["tag"]] = json.loads((self.folder / f"time_{row['tag']}.json").read_bytes())["sim_s"]
        self.passed.append(k)
        print(f"copy {row['tag']}: complete, {time.perf_counter() - t0:.0f} s", flush=True)

    def after_b_receive(self, k, stop) -> None:
        if self.role == "branch":
            super().after_b_receive(k, stop)
        elif self.trial and k > max(self.rows):
            if not self.whole_same(self.h):
                print("the trial is NOT equal to its record after the copy", flush=True)
                self.leave(BROKEN)
            raise J.StopTour("the trial is over")

    def end(self, audit, logs, stop=None, failed=None) -> None:
        try:
            F.write(self.folder / f"time_{self.now['tag']}.json", (json.dumps({"sim_s": float(self.h.d.time) - self.now["t0"]}) + "\n").encode())
        except OSError as e:
            print(f"time_{self.now['tag']}: {A.where(e)}", flush=True)
            self.leave(NOT_SAVED)
        super().end(audit, logs, stop, failed)


# ---- the main line's record, in the form that G4's judge reads -----------------------------------------------------------------------------------------------------------------------------
def runner(code: Path):
    """Round 3's runner as a module: only its way of writing numbers and arrays is used."""
    spec = importlib.util.spec_from_file_location("e9_run", code / "experiments/E9_scored_g4/run.py")
    E = importlib.util.module_from_spec(spec)
    sys.modules["e9_run"] = E
    spec.loader.exec_module(E)
    return E


def save_main(E, folder: Path, rec: dict, arrays: dict, about: dict, wall_s: float, copies: dict, sim_s: float) -> list[str]:
    """Record and arrays as round 3's runner wrote them; then a small open file with times only. Returns what is missing."""
    rec = json.loads(json.dumps(rec, default=E._jd))
    rec.setdefault("failure_reason", None)
    rec.update({**about, "scored": False, "smoke": True, "experiment": "AIM3", "trial_id": about["tid"], "wall_s": wall_s, "peak_rss_mb": E.peak_rss_mb()})
    for name, v in sorted(arrays.items()):
        F.write(folder / f"{MAIN}.{name}.npz", E.npz_bytes(v))
    F.write(folder / f"{MAIN}.json", (json.dumps(rec, indent=1) + "\n").encode())
    lack = lacks_main(folder)
    if not lack:
        F.write(folder / "flight.json", (json.dumps({"number": about["number"], "sim_s": sim_s, "copies_sim_s": copies, "wall_s": wall_s, "peak_rss_mb": rec["peak_rss_mb"]}, indent=1) + "\n").encode())
    return lack


def lacks_main(folder: Path) -> list[str]:
    try:
        r = json.loads((folder / f"{MAIN}.json").read_bytes())
        if r.get("came_apart"):
            return []
        with np.load(folder / f"{MAIN}.trace.npz") as z:
            tr, names = z["tr"], z["phases"]
        with np.load(folder / f"{MAIN}.signals.npz") as z:
            tare = "tare" in z.files
    except Exception as e:  # noqa: BLE001
        return [f"{MAIN}: {type(e).__name__}"]
    out = [k for k in ("phases", "phase_end_core_pose", "turn_logs", "handoff_logs", "ops", "plan_meta", "magnets", "t0") if not r.get(k)] + [k for k in ("safe_stop", "ops_completed", "unsupported_steps_total", "sim_time_s") if k not in r]
    if tr.ndim != 2 or tr.shape[1] != F.TRACE_COLS or not len(tr) or not len(names) or not tare:
        out.append("trace or signals")
    return out


def admit(st, P: dict) -> None:
    """The tour program accepts only the numbers that were registered when it was written. Here the numbers of P-260 are added, in this process only; the file is not changed."""
    st.SEEDS_OK = (*st.SEEDS_OK, (P["tours"][0], P["last_number"]))


def ready_module(code: Path):
    st = J.tour_module(code, A.TOUR)
    R = J.replay_tools(code, "PR3")
    mods, prov = R.module_check(), R.artifact_check(next(iter(json.loads(R.MANIFEST.read_bytes())["artifacts"])))
    bad = mods["differs"] + prov["artifacts_differ"] + prov["env_differs"]
    if not str(Path(st.TA.__file__).resolve()).startswith(str(code)) or st.AIM is not None:
        bad.append("the robot program does not come from the checked folder")
    return st, R, bad


def fly(st, d: Flight, seed: int, plan_path: Path) -> tuple:
    """(record, arrays) of a main line; a copy never comes back from here."""
    st.AIM = d
    st.reset_phase()
    try:
        rec, arrays = st.scored_tour(seed=seed, hold="c1", plan_path=str(plan_path))
        if d.role == "branch":
            A.finish_at_the_end(d, rec, arrays)
        return rec, arrays
    except J.StopTour:
        raise
    except Exception as e:  # noqa: BLE001
        came_apart = type(e).__name__ in J.SELF_FAILED
        if d.role == "branch":
            if came_apart:
                d.end(({}, {}, {}), {"turns": {}, "handoffs": {}, "carries": {}}, failed=type(e).__name__)
            print(f"program error in a copy: {A.where(e)}", flush=True)
            sys.stdout.flush()
            os._exit(BROKEN)
        if not came_apart:
            raise
        return {"came_apart": type(e).__name__, "safe_stop": None}, {}
    finally:
        try:
            st.TR.MagnetSystem.uninstall()
        except Exception:  # noqa: BLE001
            pass


def tour(a) -> int:
    code, out, P = Path(a.code).resolve(), Path(a.out).resolve(), T3.plan()
    folder, fixed = out / f"d{a.number}", json.loads(T3.FIXED.read_bytes())
    if folder.exists():
        print(f"REFUSED: {folder.name} exists")
        return REFUSED
    t = next((x for x in fixed["tours"] if x["number"] == a.number), None)
    st, _, bad = ready_module(code)                                                 # first, so that the robot's modules come from their own folders; the check of the plans loads others
    if bad:
        print(f"REFUSED: not round 3's: {bad[:5]}")
        return REFUSED
    bad = T3.same_again(code)
    if t is None or bad:
        print("REFUSED: " + ("; ".join(bad) or "the number is not in aim3_fixed.json"))
        return REFUSED
    E, path = runner(code), T3.PLANS / f"seq_{a.number}.json"
    admit(st, P)
    about = {"tid": f"d{a.number}", "number": a.number, "draw_seed": a.number, "row": P["row"], "unscored": True, "plan_sha256": t["plan_sha256"], "table_sha256": T3.sha(T3.FIXED.read_bytes()), "aimed_at": {r["tag"]: r["hand_deg"] for r in fixed["rows"] if r["tour"] == a.number}}
    d = Flight([r for r in fixed["rows"] if r["tour"] == a.number], folder, {**about, "job": f"d{a.number}", "tour": f"d{a.number}", "round": "AIM3"})
    t0 = time.perf_counter()
    try:
        rec, arrays = fly(st, d, a.number, path)
        lack = save_main(E, folder, rec, arrays, about, time.perf_counter() - t0, d.copies, float(d.h.d.time))
    except Exception as e:  # noqa: BLE001
        print(f"program error: {A.where(e)}", flush=True)
        return BROKEN
    print("main line: " + ("complete" if not lack else "NOT SAVED: " + "; ".join(lack)), flush=True)
    return NOT_SAVED if lack else DONE


def trial(a) -> int:
    code, out, tr = Path(a.code).resolve(), Path(a.out).resolve(), T3.plan()["trial"]
    folder = out / "trial"
    if folder.exists():
        print("REFUSED: trial exists")
        return REFUSED
    st, R, bad = ready_module(code)
    t = next(x for x in json.loads((code / "experiments/E9_scored_g4/pilot_r3/trials.json").read_bytes())["trials"] if x["tid"] == tr["tour"])
    record = json.loads((R.REC_DIR / f"{tr['tour']}.json").read_bytes())
    if bad or R.sha256(code / t["plan"]) != record["plan_sha256"] or t["fault"] is not None or t["hold"] != "c1" or f"T1_{tr['receive']}" not in record["phases"] or tr["tag"] not in record["turn_logs"]:
        print(f"REFUSED: not round 3's: {bad[:5]}")
        return REFUSED
    same = J.same_as_record(R, st, tr["tour"], record)

    def whole(h) -> bool:
        c = R.compare(h, [str(x) for x in st.HO.PHASES], tr["tour"])
        return bool(c.get("trace_identical") and c.get("signals_identical"))
    d = Flight([{"receive": tr["receive"], "tag": tr["tag"], "hand_deg": [0.0, 0.0, 0.0]}], folder, {"job": "trial", "tour": tr["tour"], "round": "PR3", "unscored": True}, trial=lambda h, tag, audit: same(h, tag, audit)["same"], whole_same=whole)
    try:
        fly(st, d, t["seed"], code / t["plan"])
    except J.StopTour:
        F.write(folder / "flight.json", (json.dumps({"number": tr["tour"], "sim_s": float(d.h.d.time), "copies_sim_s": d.copies, "equal_to_the_record": True}, indent=1) + "\n").encode())
        print("trial: main line and copy equal the record bit for bit", flush=True)
        return DONE
    except Exception as e:  # noqa: BLE001
        print(f"program error: {A.where(e)}", flush=True)
        return BROKEN
    print("the known tour ended before the trial was over")
    return BROKEN


# ---- plans and gaps, no step ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def forbid_steps() -> None:
    import mujoco

    def no_step(*_a, **_k):
        raise RuntimeError("no simulation step here")
    mujoco.mj_step = mujoco.mj_step1 = mujoco.mj_step2 = no_step


def make_plan(a) -> int:
    """compile_batch.py's own functions, one number in one process, without its pool: a pool's worker would outlive a killed parent."""
    code, out, c = Path(a.code).resolve(), Path(a.out).resolve(), T3.plan()["compiler"]
    if any(J.blob((code / p).read_bytes()) != s for p, s in J.blobs().items() if p.startswith(("experiments/D28_g4_planner/", "experiments/D22_face_reach/", "experiments/D26_handoff_pilot/", "src/"))):
        print("REFUSED: the compiler is not round 3's version")
        return REFUSED
    forbid_steps()
    sys.path.insert(0, str(code / "experiments/D28_g4_planner"))
    import compile_batch as CB
    work, final = out / "_plan", out / "plans" / f"seq_{a.number}.json"
    work.mkdir(parents=True, exist_ok=True)
    CB._init(c["k"], c["exclude_ranks"])
    t0 = time.perf_counter()
    r = CB._one((0, c["length"], a.number, str(work), c["allowed_tag"], f"{T3.plan()['row']}: aiming step 3, development, UNSCORED; settings of round 3"))
    if r["fail"]:
        if r["fail"].get("kind") == "harness":
            print("program error in the compiler", flush=True)
            return BROKEN
        print(f"no plan: {r['fail'].get('kind')}", flush=True)
        F.write(out / "plans" / f"none_{a.number}.json", (json.dumps(F.plain(r["fail"]), indent=1) + "\n").encode())
        return OTHER
    data = (work / f"seq_{a.number}.json").read_bytes()
    bad = T3.gate(code, a.number, json.loads(data))
    if bad:
        print("round 3's gate for plans fails: " + "; ".join(bad)[:300], flush=True)
        return BROKEN
    F.write(final, data)
    print(f"plan {a.number}: made, {time.perf_counter() - t0:.0f} s", flush=True)
    return DONE


def gaps(a) -> int:
    """As aim_geometry.py, for the half turns of one new plan: with angle zero and with the angle."""
    code, out, P = Path(a.code).resolve(), Path(a.out).resolve(), T3.plan()
    p = json.loads((out / "plans" / f"seq_{a.number}.json").read_bytes())
    rows = T3.rows(p, a.number)
    sys.argv = ["clearance_remeasure.py", "measure", "--code", str(code), "--out", str(out)]
    import clearance_remeasure as G
    M = G.Measure(code)
    res = {r["tag"]: {n: one_gap(G, M, p["ops"], r, h) for n, h in (("angle zero", [0.0, 0.0, 0.0]), ("with the angle", r["hand_deg"]))} for r in rows}
    least = {t: v["with the angle"]["least_mm"] for t, v in res.items() if v["with the angle"]["reached"]}
    ok = len(least) == len(rows) and all(v >= P["gap_at_least_mm"] for v in least.values())
    F.write(out / "plans" / f"gaps_{a.number}.json", (json.dumps(F.plain({"number": a.number, "ok": ok, "least_mm": least, "turns": res}), indent=1) + "\n").encode())
    print(f"gaps {a.number}: " + ("all reached, smallest " + (f"{min(least.values()):.1f} mm" if least else "none to reach") if ok else f"NOT reached or below {P['gap_at_least_mm']:g} mm"), flush=True)
    return DONE if ok else OTHER


def one_gap(G, M, ops: list, r: dict, hand: list) -> dict:
    c, sc, RC, TT = M.c, M.sc, M.RC, M.TT
    C, block = c.G["C"], ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube", "robot_stand")
    o = [x for x in ops if x["op"] in ("a_receive", "b_receive")][r["receive"] - 1]
    ch = o["plan"]["chosen"]
    qB = c.b_conf(o["B_gid"], TT.DEPTHS["c1"])["q"]
    p, R = aim_hand.turned(np.array(ch["p_grasp"]), np.array(ch["R_grasp"]), C, hand)
    W = [np.asarray(ch["q_app"], float)]
    for s in np.linspace(0, 1, 6):
        q = TT.ik1(c.mA, c.dA, p - (1 - s) * RC.APPROACH * R[:, 2], R, [W[-1]])
        if q is None:
            return {"reached": False}
        W.append(q)
    seen = []

    def least():
        seen.append(min(1e3 * M.real.best[k][0] for k in block))
    sc.set_cube("full")
    sc.set_arm("B", qB, "closed")
    M.begin()
    for u, v in zip(W[:-1], W[1:]):
        for q in G.fine(u, v, M.step):
            sc.set_arm("A", q, "open")
            M.pose({"A": "free", "B": "grasp"}, stand=True)
    least()
    M.begin()
    sc.set_arm("A", W[-1], "closed")
    M.pose({"A": "grasp", "B": "grasp"}, stand=True)
    least()
    M.begin()
    g = c.grasps[o["B_gid"]]
    away = RC.to_base("B", g["p"] + np.array([1.0, 0, 0]), np.eye(3), 1.0)[0] - RC.to_base("B", g["p"], np.eye(3), 1.0)[0]
    L, (fp, fR) = [qB], TT.fk(c.mB, c.dB, qB)
    for s in np.linspace(0, 1, 9)[1:]:
        q = TT.ik1(c.mB, c.dB, fp + s * RC.APPROACH * away, fR, [L[-1]])
        if q is None:
            return {"reached": False}
        L.append(q)
    for q in L:
        sc.set_arm("B", q, "open")
        M.pose({"A": "grasp", "B": "grasp"}, stand=True)
    least()
    return {"reached": True, "least_mm": round(min(seen), 2), "moving in, closed, B away": [round(x, 2) for x in seen], "joint_margin_deg": round(min(RC.margin_deg(c.mA, q) for q in W), 1)}


# ---- inputs ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def dry(a) -> int:
    """Inputs of round 3 without MuJoCo, the trial's record, and the fixed file if it exists."""
    sys.modules.setdefault("mujoco", None)
    code, bad = Path(a.code).resolve(), []
    for p, s in J.blobs().items():
        if not (code / p).is_file() or J.blob((code / p).read_bytes()) != s:
            bad.append(f"not round 3's version: {p}")
    new = J.inserted((HERE / A.TOUR).read_text(encoding="utf-8"), (code / J.FROZEN).read_text(encoding="utf-8"))
    if new is None or len(new) != 9:
        bad.append(f"{A.TOUR} is not the frozen file with nine lines added")
    base = code / "experiments/E9_scored_g4/pilot_r3"
    man = json.loads((base / "run/results/MANIFEST.json").read_bytes())
    bad += [f"input differs: {x}" for x, h in man["artifacts"].items() if not (code / x).is_file() or hashlib.sha256((code / x).read_bytes()).hexdigest() != h]
    from importlib.metadata import version
    now = {"numpy": np.__version__, "scipy": version("scipy"), "mujoco": version("mujoco"), "python": ".".join(map(str, sys.version_info[:3]))}
    bad += [f"{k} was {man['environment'].get(k)}, is {v}" for k, v in now.items() if str(man["environment"].get(k)) != v]
    bad += A.ledger_ok(base, T3.plan()["trial"]["tour"])
    P = T3.plan()
    first, n = [], P["tours"][0]
    while len(first) < len(P["tours"]):
        if T3.fits(n):
            first.append(n)
        n += 1
    if first != P["tours"]:
        bad.append("the ten numbers are not the first that fit")
    T3.numbers()
    made = T3.FIXED.is_file()
    bad += T3.same_again(code) if made else []
    print(f"program files compared: {len(J.blobs())}; plans and angles: " + ("fixed, " + ("the same again" if not bad else "see below") if made else "not made yet"))
    print("DRY RUN: " + ("all inputs ready" if not bad else "NOT READY:\n  " + "\n  ".join(bad[:40])))
    return REFUSED if bad else DONE


def load(a) -> int:
    forbid_steps()
    code = Path(a.code).resolve()
    st, _, bad = ready_module(code)
    E = runner(code)
    admit(st, T3.plan())
    n = T3.plan()["tours"][0]
    if not any(lo <= n <= hi for lo, hi in st.SEEDS_OK) or not callable(st.scored_tour) or not callable(E._jd):
        bad.append("the tour program lacks something")
    print("LOADED" if not bad else "NOT READY: " + "; ".join(bad))
    return REFUSED if bad else DONE


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "gaps", "trial", "tour", "dry", "load"):
        s = sub.add_parser(name)
        s.add_argument("--code", required=True)
        if name not in ("dry", "load"):
            s.add_argument("--out", required=True)
        if name in ("plan", "gaps", "tour"):
            s.add_argument("--number", type=int, required=True)
    a = ap.parse_args()
    return {"plan": make_plan, "gaps": gaps, "trial": trial, "tour": tour, "dry": dry, "load": load}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
