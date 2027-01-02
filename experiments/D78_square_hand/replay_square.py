"""D78: one recorded tour of practice round 4 flown again up to its chosen turns; at each of them two to four copies (plan.json) branch off before arm B closes (DEVELOPMENT; UNSCORED; prepared 2027-01-01, never run).

  python -B replay_square.py run  --job s28173 --code CODE --out DIR      started by launch.py only
  python -B replay_square.py dry  --code CODE                             every input, without MuJoCo
  python -B replay_square.py load --code CODE                             loads the real tour program; a simulation step raises an error

The tour program is the frozen seq_tour.py of CODE, loaded as it is; no file of it is changed or copied. In this process two functions get a shell around them: Handoff.__init__ (keeps the object) and the arm's move (the branch point: arm B is at the
grasp, its fingers are open). Main line = the turn as flown. It must equal its record bit for bit before the copies and again after the turn; otherwise nothing further is simulated and the sealed files stay closed.
Copies (os.fork, one after another; each ends after its turn):
  waited    nothing but 1.3 s of waiting. The other copies are compared with it, not with the record
  squared   arm B turns its last joint until its hand stands as the plan has it: from its own joint angles, nothing else (moves.py)
  no_lean   the simulated cube is turned BY HAND about its centre until it no longer leans about the turn's axis. A diagnosis only, never part of an evaluation
  both      first no_lean, then squared
All copies are 1.3 s longer than the record before the grip. The drift and the twist are what the robot's own move() measures, from after these 1.3 s on.
Files named SEALED hold the values; only read.py opens them, after everything has ended. This program prints names and times.
Exit codes: 0 done; 2 refused; 4 a copy was killed from outside; 5 program error, or not equal to the record; 7 a file could not be saved.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import importlib.util
import json
import os
import signal
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import files as F  # noqa: E402
import moves as M  # noqa: E402

PLAN, BLOBS = HERE / "plan.json", HERE / "py_blobs_pr4.tsv"
ROUND = "experiments/E9_scored_g4/pilot_r4"
DONE, REFUSED, KILLED, BROKEN, NOT_SAVED = 0, 2, 4, 5, 7
OWN = ("experiments/D78_square_hand/", "experiments/D41_rca_replay/")
EVERY_S = 0.02                                                                     # seconds between two stored states of the turn
BY_HAND = "DIAGNOSTIC_STATE_EDIT: the simulated cube was turned by hand before this turn (D78); a diagnosis only, outside every evaluation; say so wherever it is quoted"


class StopTour(BaseException):
    """Ends the main line after its last turn; no handler in the tour catches it."""


def plan() -> dict:
    return json.loads(PLAN.read_bytes())


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def blob(path: Path) -> str:
    b = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def die_with(parent: int) -> None:
    """The kernel ends this process when ``parent`` ends (as in D62: on 2026-12-24 a killed launcher left a replay behind)."""
    ctypes.CDLL(None, use_errno=True).prctl(1, int(signal.SIGKILL), 0, 0, 0)
    if os.getppid() != parent:
        os._exit(KILLED)


def where(e: BaseException) -> str:
    """Kind and place of an error, not its text: the text could hold a value."""
    return f"{type(e).__name__} in " + " < ".join(f"{Path(f.filename).name}:{f.lineno}" for f in reversed(traceback.extract_tb(e.__traceback__)[-4:]))


def name_of(tag: str, copy: str) -> str:
    return f"SEALED_{tag}__{copy}"


# ---- the simulated things, only touched here --------------------------------------------------------------------------------------------------------------------------------
class Hands:
    """What the copies need of the simulation."""

    def __init__(self, arm):
        self.arm = arm

    def from_joints(self) -> np.ndarray:
        """Arm B's hand from its own seven joint angles: forward kinematics on a second, empty state (as the frozen b_fk). Nothing of the cube or of arm A gets in."""
        import mujoco
        m, d2 = self.arm.m, mujoco.MjData(self.arm.m)
        d2.qpos[self.arm.qB] = self.arm.d.qpos[self.arm.qB]
        mujoco.mj_kinematics(m, d2)
        return d2.xmat[self.arm.bodyB].reshape(3, 3).copy()

    def state(self) -> dict:
        a, d = self.arm, self.arm.d
        R = lambda b: np.array(d.xmat[b].reshape(3, 3))  # noqa: E731
        return {"t": float(d.time), "q7": float(d.qpos[a.qB[6]]), "q7_told": float(a.roll_cmd()), "ctrl_gB": float(d.ctrl[a.gB]), "rolling": float(bool(a.acc.get("rolling"))), "R_A": R(a.baseA), "p_A": np.array(d.xpos[a.baseA]), "R_B": R(a.bodyB), "p_B": np.array(d.xpos[a.bodyB]),
                "R_cube": R(a.core), "p_cube": np.array(d.xpos[a.core]), "pieces": np.array(a.ro.poses(d)[1])}

    def turn_cube(self, R_new) -> dict:
        """The cube turned by hand about its centre, as D51's apply_edit does it: only the free joint's orientation; the log of the run names it."""
        import mujoco
        m, d, a = self.arm.m, self.arm.d, self.arm
        j = m.joint("core_free").id
        qa, va = int(m.jnt_qposadr[j]), int(m.jnt_dofadr[j])

        def pressed() -> float:
            d2 = mujoco.MjData(m)
            d2.qpos[:], d2.qvel[:], d2.ctrl[:] = d.qpos, d.qvel, d.ctrl
            if m.na:
                d2.act[:] = d.act
            mujoco.mj_forward(m, d2)
            cube, robot = set(map(int, a.ro.geom_ids)), set(map(int, [*a.gA_all, *a.gB_all, *a.tipsA, *a.tipsB]))
            return max([0.0] + [-float(d2.contact.dist[i]) * 1e3 for i in range(int(d2.ncon)) if len({int(d2.contact.geom1[i]), int(d2.contact.geom2[i])} & cube) == 1 and {int(d2.contact.geom1[i]), int(d2.contact.geom2[i])} & robot])
        log = {"pressed_before_mm": pressed()}
        old = M.from_quat(d.qpos[qa + 3:qa + 7])
        q = M.to_quat(R_new)
        d.qvel[va + 3:va + 6] = M.from_quat(q).T @ (old @ np.array(d.qvel[va + 3:va + 6]))
        d.qpos[qa + 3:qa + 7] = q
        log["pressed_after_mm"] = pressed()
        a.sim.violations.append(BY_HAND)
        if getattr(a.sim, "_snap", None) is not None:                                   # this one edit only; any other write is still caught
            a.sim._snap["qpos"], a.sim._snap["qvel"] = np.array(d.qpos, copy=True), np.array(d.qvel, copy=True)
        return log


def square(arm, hands, R_plan, half: int) -> dict:
    """The robot's part: read the own joints, turn the last joint by what is missing, rest. Says what it did. ``half``: quarter turns of the move that follows, 1, 2 or 3."""
    by, axis = M.angle(hands.from_joints(), R_plan)
    roll = float(np.degrees(arm.roll_sign * -np.pi / 2 * {1: 1, 2: 2, 3: -1}[half]))
    why = M.refused(by, axis, float(np.degrees(arm.d.qpos[arm.qB[6]])), roll)
    log = {"by_deg": by, "axis_off_deg": axis, "q7_before_deg": float(np.degrees(arm.d.qpos[arm.qB[6]])), "roll_to_come_deg": roll, "refused": why}
    if why:
        arm.step(arm.secs(M.SQUARE_S) + arm.secs(M.REST_S))
        return log
    n = arm.secs(M.SQUARE_S)
    for q in M.profile(arm.roll_cmd(), float(np.radians(by)), n, n * arm.m.opt.timestep):
        arm.set_roll(*q)
        arm.step(1)
    arm.set_roll(arm.roll_cmd())
    arm.step(arm.secs(M.REST_S))
    arm.roll0 = arm.roll_cmd()                                                         # the move rolls back to where the hand now stands (turn_y sets it in the same way)
    left, _ = M.angle(hands.from_joints(), R_plan)
    return {**log, "left_deg": left, "q7_after_deg": float(np.degrees(arm.d.qpos[arm.qB[6]]))}


class Director:
    """Stands around the arm's move."""

    def __init__(self, tags: dict, plans: dict, before, after, folder: Path, about: dict, hands=Hands, fork=os.fork, leave=os._exit):
        self.tags, self.plans, self.before, self.after, self.folder, self.about, self.hands, self.fork, self.leave = tags, plans, before, after, folder, about, hands, fork, leave
        self.role, self.h, self.passed = "main", None, []

    def move(self, original, arm, mv):
        tag = str(self.h.phase).removeprefix("TURN_")
        if self.role != "main" or tag not in self.tags:
            return original(arm, mv)
        if not (b := self.before(self.h, tag))["same"]:
            print(f"main line {tag}: NOT equal to its record before the turn", flush=True)
            self.leave(BROKEN)
        for copy in self.tags[tag]:
            sys.stdout.flush()
            sys.stderr.flush()
            me = os.getpid()
            pid = self.fork()
            if pid == 0:
                die_with(me)
                self.role = "copy"
                self.fly(original, arm, mv, tag, copy, b)
            code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
            if code != DONE:
                print(f"copy {tag} {copy}: ended with {code}; nothing further is simulated", flush=True)
                self.leave(KILLED if code < 0 else code)
            print(f"copy {tag} {copy}: complete", flush=True)
        out = self.fly(original, arm, mv, tag, "flown", b)
        self.passed.append(tag)
        if self.passed == list(self.tags):
            raise StopTour
        return out

    def fly(self, original, arm, mv, tag: str, copy: str, before: dict):
        """The turn, as flown or changed, with its states written down. A copy never comes back from here."""
        t0, hands, rows, h = time.perf_counter(), self.hands(arm), [], self.h
        row0, step, every = len(h.trace), arm.step, max(1, arm.secs(EVERY_S))

        def watched(n: int = 1) -> None:                                            # the same steps in the same order, a look in between
            for i in range(0, n, every):
                step(min(every, n - i))
                watched.k += min(every, n - i)
                if watched.k >= every:
                    watched.k = 0
                    rows.append(hands.state())
        watched.k = 0
        out, failed, done, R_plan = None, None, {}, np.array(self.plans[tag]["R_grasp"], float)
        first = hands.state()
        arm.step = watched
        try:
            if copy in ("no_lean", "both"):
                R_new = M.without_lean(first["R_A"], first["R_cube"])
                done["cube_by_hand"] = {"disclosure": BY_HAND, "crooked_before_deg": M.crooked(first["R_A"], first["R_cube"]), "crooked_set_deg": M.crooked(first["R_A"], R_new), **hands.turn_cube(R_new)}
            if copy in ("waited", "no_lean"):
                arm.step(arm.secs(M.SQUARE_S) + arm.secs(M.REST_S))                        # as many steps as squaring takes
            if copy in ("squared", "both"):
                done["squared"] = square(arm, hands, R_plan, mv.quarter_turns)
            start, touched = hands.state(), {k: v for k, v in arm.acc.items() if k in ("pen_pad", "robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand")}
            out = original(arm, mv)
        except Exception as e:  # noqa: BLE001
            if copy == "flown" or type(e).__name__ != "NumericalFailure":
                print(f"{tag} {copy}: program error: {where(e)}", flush=True)
                self.leave(BROKEN)
            failed, start, touched = type(e).__name__, first, {}                       # the simulation came apart: a result of the change, not of the program
        finally:
            arm.step = step
        same = None
        if copy == "flown":
            same = self.after(h, tag, out)
            if not same["same"]:
                print(f"main line {tag}: NOT equal to its record after the turn", flush=True)
                self.leave(BROKEN)
        lack = self.save(tag, copy, {"before_the_turn": before, "after_the_turn": same, "done": done, "failed": failed, "touched_before_the_move": touched, "R_plan": R_plan, "first": first, "start": start, "move": out, "wall_s": time.perf_counter() - t0,
                                     "violations": list(arm.sim.violations), "samples": h.mon.samples.get(h.phase, [])}, rows, np.array(h.trace, float)[row0:])
        if lack:
            print(f"{tag} {copy}: NOT SAVED: {'; '.join(lack)}", flush=True)
            self.leave(NOT_SAVED)
        if copy != "flown":
            sys.stdout.flush()
            sys.stderr.flush()
            self.leave(DONE)
        return out

    def save(self, tag, copy, rec: dict, rows: list, trace) -> list:
        name = name_of(tag, copy)
        try:
            S = rec.pop("samples")
            arrays = {"trace": trace, **{f"row_{k}": np.array([r[k] for r in rows]) for k in (rows[0] if rows else {})}, **{f"sample_{k}": np.array([s[k] for s in S]) for k in (S[0] if S else {})}}
            F.save(self.folder, name, {"what": "SEALED: only read.py opens this, after everything has ended", **self.about, "tag": tag, "copy": copy, **rec}, arrays)
            return lacks(self.folder, name)
        except Exception as e:  # noqa: BLE001
            return [where(e)]


def lacks(folder: Path, name: str) -> list:
    """What a file lacks; names only, never a value."""
    try:
        r, z = F.load(folder, name)
    except Exception as e:  # noqa: BLE001
        return [f"{name}: {type(e).__name__}"]
    if r.get("failed"):
        return []
    m, out = r.get("move") or {}, []
    num = lambda x: isinstance(x, (int, float)) and np.isfinite(x)  # noqa: E731
    out += [f"move: {k}" for k in ("nontarget_drift_deg", "core_rot_deg", "core_slip_mm", "turn_error_deg", "ft_tau_z_max_Nm", "pen_pad_mm", "pen_cubie_mm", "rollback_rot_deg") if not num(m.get(k))]
    if r["copy"] in ("squared", "both") and not ("refused" in ((r.get("done") or {}).get("squared") or {})):
        out.append("what the last joint did")
    if r["copy"] in ("no_lean", "both") and not ((r.get("done") or {}).get("cube_by_hand") or {}).get("crooked_set_deg"):
        out.append("what was done to the cube")
    n = len(z.get("row_t", []))
    out += [f"row_{k}" for k in ("q7", "q7_told", "rolling", "R_A", "R_B", "R_cube", "p_cube", "pieces") if len(z.get(f"row_{k}", [])) != n or not n or not np.isfinite(z[f"row_{k}"]).all()]
    out += [f"sample_{k}" for k in ("t", "tau", "apB") if not len(z.get(f"sample_{k}", []))]
    return out + ([] if len(z.get("trace", [])) else ["trace"])


# ---- the real tour ---------------------------------------------------------------------------------------------------------------------------------------------------------------
def tools(code: Path):
    """D41's bit-for-bit comparison and its checks, pointed at round 4."""
    spec = importlib.util.spec_from_file_location("d41_replay", code / "experiments/D41_rca_replay/replay.py")
    R = importlib.util.module_from_spec(spec)
    sys.modules["d41_replay"] = R
    spec.loader.exec_module(R)
    R.REPO, R.REC_DIR, R.MANIFEST, R.BLOBS = code, code / ROUND / "run/results/PR4", code / ROUND / "run/results/MANIFEST.json", BLOBS
    return R


def tour_program(code: Path):
    for p in (code / "src", code / "experiments/D28_g4_planner"):
        sys.path.insert(0, str(p))
    import seq_tour
    return seq_tour


def strange(R, st, code: Path) -> list:
    mods = R.module_check()
    bad = [f"{f} is not round 4's version" for f in mods["differs"]] + [f"{f} was not there in round 4" for f in mods["not_in_pilot_commit"] if not f.startswith(OWN)]
    return bad + ([] if str(Path(st.__file__).resolve()).startswith(str(code)) else ["the tour program does not come from the clone"])


def chosen(ops: list, turn_logs: dict) -> dict:
    """Turn -> the plan's grasp for it, in the order in which the tour flew them."""
    turns = [o for o in ops if o["op"] == "turn"]
    return {tag: {**turns[i]["plan"]["chosen"], "side": turns[i]["side"], "move": turns[i]["move"]} for i, tag in enumerate(turn_logs)}


def moves_equal(out: dict, recorded: dict) -> list:
    """Every number of the move against the record's (the tour adds its judgements later; they are not here yet)."""
    return [k for k, v in out.items() if k != "obs" and F.plain(v) != recorded.get(k)]


def run(a) -> int:
    code, folder, j = Path(a.code).resolve(), Path(a.out).resolve() / a.job, plan()["jobs"][a.job]
    if folder.exists():
        print("REFUSED: the folder of this job exists")
        return REFUSED
    if (bad := inputs(code)):
        print("REFUSED: " + "; ".join(bad[:20]))
        return REFUSED
    st = tour_program(code)
    R = tools(code)
    t = next(x for x in json.loads((code / ROUND / "trials.json").read_bytes())["trials"] if x["tid"] == a.job)
    record, prov = json.loads((R.REC_DIR / f"{a.job}.json").read_bytes()), R.artifact_check(t["plan"])
    if (bad := strange(R, st, code) + prov["artifacts_differ"] + prov["env_differs"]):
        print("REFUSED: " + "; ".join(bad[:20]))
        return REFUSED

    def before(h, tag) -> dict:
        c = R.compare(h, [str(x) for x in st.HO.PHASES], a.job)
        return {"same": bool(c.get("trace_identical") and c.get("signals_identical") and c.get("phase_names_match")), "rows": c.get("trace_rows_replayed"), "values": c.get("signal_values_compared")}

    def after(h, tag, out) -> dict:
        c, other = before(h, tag), moves_equal(out, record["turn_logs"][tag]["move"])
        return {**c, "same": c["same"] and not other, "other": other}
    d = Director(j["tags"], chosen(json.loads((code / t["plan"]).read_bytes())["ops"], record["turn_logs"]), before, after, folder, {"job": a.job, "unscored": True, "plan_sha256": record["plan_sha256"]})
    original, init = st.FR.FreshArm.move, st.HO.Handoff.__init__

    def keep(self, *x, **y):
        init(self, *x, **y)
        d.h = self
    st.HO.Handoff.__init__ = keep
    st.FR.FreshArm.move = lambda arm, mv: d.move(original, arm, mv)
    st.reset_phase()
    try:
        st.scored_tour(seed=t["seed"], hold=t["hold"], plan_path=str(code / t["plan"]))
        print("the tour ended before the last turn")
        return BROKEN
    except StopTour:
        if (bad := strange(R, st, code)):
            print("PROGRAM: " + "; ".join(bad[:20]))
            return BROKEN
        F.write(folder / "main_line.json", (json.dumps({"job": a.job, "turns": d.passed, "equal_to_the_record": True, "inputs_checked": prov["artifacts_checked"]}) + "\n").encode())
        print("main line: complete, equal to its record at every turn", flush=True)
        return DONE
    except Exception as e:  # noqa: BLE001
        print(f"program error: {where(e)}", flush=True)
        if d.role != "main":
            os._exit(BROKEN)
        return BROKEN
    finally:
        try:
            st.TR.MagnetSystem.uninstall()
        except Exception:  # noqa: BLE001
            pass


def inputs(code: Path) -> list:
    """Every input without MuJoCo: program files, round 4's list of inputs, versions, its ledger, the chosen turns."""
    from importlib.metadata import version
    bad = []
    for line in BLOBS.read_text(encoding="utf-8").splitlines():
        want, path = line.split("\t", 1)
        if path.startswith(("src/", "experiments/D18_", "experiments/D26_", "experiments/D28_g4_planner/seq_tour", "experiments/D28_g4_planner/aim", "experiments/D28_g4_planner/turn_log", "experiments/D41_", "experiments/G3_env/")) and (not (code / path).is_file() or blob(code / path) != want):
            bad.append(f"{path} is not round 4's version")
    res = code / ROUND / "run/results"
    man = json.loads((res / "MANIFEST.json").read_bytes())
    bad += [f"input differs: {x}" for x, h in man["artifacts"].items() if not (code / x).is_file() or sha(code / x) != h]
    now = {"numpy": version("numpy"), "scipy": version("scipy"), "mujoco": version("mujoco"), "python": ".".join(map(str, sys.version_info[:3]))}
    bad += [f"{k} is {v}, round 4 had {man['environment'].get(k)}" for k, v in now.items() if str(man["environment"].get(k)) != v]
    ledger = {e["tid"]: e for e in map(json.loads, (res / "LEDGER.txt").read_text(encoding="utf-8").splitlines())}
    for job, j in plan()["jobs"].items():
        e, f = ledger[job], res / "PR4" / job
        for path, h in ((f"{f}.json", e["sha256"]), (f"{f}.trace.npz", e["arrays"]["trace"]), (f"{f}.signals.npz", e["arrays"]["signals"])):
            if not Path(path).is_file() or sha(Path(path)) != h:
                bad.append(f"{Path(path).name} is not as in round 4's ledger")
        r = json.loads(Path(f"{f}.json").read_bytes())
        t = next(x for x in json.loads((code / ROUND / "trials.json").read_bytes())["trials"] if x["tid"] == job)
        if t["fault"] or t["scored"] or t["hold"] != "c1" or sha(code / t["plan"]) != r["plan_sha256"]:
            bad.append(f"{job}: wrong tour or plan")
        c = chosen(json.loads((code / t["plan"]).read_bytes())["ops"], r["turn_logs"])
        bad += [f"{job} {g}: not a half turn at a side, or not in this order" for g in j["tags"] if g not in c or c[g]["side"] == "+x" or not c[g]["move"].endswith("2") or c[g]["move"] != r["turn_logs"][g]["face"]]
        if [g for g in r["turn_logs"] if g in j["tags"]] != list(j["tags"]):
            bad.append(f"{job}: order of the turns")
    return bad


def dry(a) -> int:
    sys.modules["mujoco"] = None
    bad = inputs(Path(a.code).resolve())
    print("DRY RUN: " + ("all inputs ready" if not bad else "NOT READY:\n  " + "\n  ".join(bad[:40])))
    return REFUSED if bad else DONE


def still(st, code: Path, job: str) -> list:
    """The real robot and cube, built as the tour builds them, up to the first step (which raises): do the copies' two tools do with them what they say? Nothing moves."""
    record = json.loads((code / ROUND / f"run/results/PR4/{job}.json").read_bytes())
    t = next(x for x in json.loads((code / ROUND / "trials.json").read_bytes())["trials"] if x["tid"] == job)
    plans = chosen(json.loads((code / t["plan"]).read_bytes())["ops"], record["turn_logs"])
    st.SQR.SQ.clear()                                                                  # the next five lines: seq_tour.run
    st.SQR.SQ.update(st.FR.FROZEN_ARMS["b1c"])
    st.TR.configure({"insertion_u": st.HO.HOLDS[t["hold"]]}, st.TR.start_draw(t["seed"]))
    st.FR.FreshArm.ABORT_IF_VOID = False
    arm = st.FR.FreshArm.__new__(st.FR.FreshArm)
    try:
        arm.__init__(st.TR.L, st.TR.HC, st.TR.DEFAULTS["grip"], config=st.RA.RunConfig(policy=st.RA.ZeroResidual(), seed=t["seed"], trace=False))
        return ["the robot was built without a step"]
    except RuntimeError as e:
        if "no simulation step here" not in str(e):
            raise
    bad, hands = [], Hands(arm)
    for tag in plan()["jobs"][job]["tags"]:
        c, R = plans[tag], np.array(plans[tag]["R_grasp"], float)
        for add in (0.0, 5.0):                                                         # the planned grasp; the same with the last joint five degrees further
            arm.d.qpos[arm.qB] = np.array(c["q_grasp"]) + np.array([0, 0, 0, 0, 0, 0, np.radians(add)])
            by, axis = M.angle(hands.from_joints(), R)
            if abs(by + add) > 1e-3 or axis > 1e-3:
                bad.append(f"{tag}: the hand reckoned from the joints is not the plan's")
        why = M.refused(5.0, 0.0, float(np.degrees(c["q_app"][6])), float(np.degrees(arm.roll_sign * -np.pi)))
        bad += [f"{tag}: {why}"] if why else []
    import mujoco
    mujoco.mj_forward(arm.m, arm.d)
    s = hands.state()
    want = s["R_A"] @ M.turn(np.radians([0.4, -0.3, 1.1])) @ np.round(s["R_A"].T @ s["R_cube"])
    hands.turn_cube(want)
    mujoco.mj_forward(arm.m, arm.d)
    lean = hands.state()
    hands.turn_cube(M.without_lean(lean["R_A"], lean["R_cube"]))
    mujoco.mj_forward(arm.m, arm.d)
    end = hands.state()
    if not np.allclose(M.crooked(lean["R_A"], lean["R_cube"]), [0.4, -0.3, 1.1], atol=1e-6) or not np.allclose(M.crooked(end["R_A"], end["R_cube"]), [0.4, -0.3, 0.0], atol=1e-6) or not np.allclose(end["p_cube"], s["p_cube"], atol=1e-12) or not np.allclose(end["pieces"], s["pieces"], atol=1e-9):
        bad.append("the cube is not turned as a whole about its centre")
    if end["pieces"].shape != (26, 3, 3) or len(arm.sim.violations) != 2:
        bad.append("pieces or the note of the edit")
    return bad


def load(a) -> int:
    """As far as run can go without a step."""
    import mujoco

    def no_step(*_a, **_k):
        raise RuntimeError("no simulation step here")
    mujoco.mj_step = mujoco.mj_step1 = mujoco.mj_step2 = no_step
    code = Path(a.code).resolve()
    st = tour_program(code)
    R = tools(code)
    bad = strange(R, st, code)
    need = {"the arm's move": st.FR.FreshArm.move, "roll": st.FR.FreshArm.set_roll, "told roll": st.FR.FreshArm.roll_cmd, "seconds": st.FR.FreshArm.secs, "handoff": st.HO.Handoff.__init__, "tour": st.scored_tour}
    bad += [f"{k} is missing" for k, v in need.items() if not callable(v)]
    bad = bad or still(st, code, "s28173") + strange(R, st, code)
    print("LOADED: every program file is round 4's; hand and cube do what the copies need" if not bad else "NOT READY: " + "; ".join(bad))
    return REFUSED if bad else DONE


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--job", required=True, choices=sorted(plan()["jobs"]))
    r.add_argument("--code", required=True)
    r.add_argument("--out", required=True)
    for name in ("dry", "load"):
        sub.add_parser(name).add_argument("--code", required=True)
    a = ap.parse_args()
    return {"run": run, "dry": dry, "load": load}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
