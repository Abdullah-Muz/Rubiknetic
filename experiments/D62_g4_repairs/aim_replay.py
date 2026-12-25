"""D62, aiming (P-243): one recorded tour of round 3 replayed once; before chosen receives of arm A a copy branches off in which the hand is turned by the angle of the table (DEVELOPMENT; UNSCORED; never run, 2026-12-24).

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot;
it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

  python -B aim_replay.py run  --job NAME --code CODE --out DIR      started by aim_launch.py only
  python -B aim_replay.py dry  --code CODE                           every input, without MuJoCo
  python -B aim_replay.py load --code CODE                           loads the real tour program; a simulation step raises an error

Branch point: arm A's last receive before the half turn, after its way there (phase T1), before it moves in (R1). Before every branch the replay must equal its record bit for bit. A branch ends after the next handoff, or
with the tour. The branch "zero" goes the same way with angle zero and must equal the record bit for bit to its end.
Everything that a branch makes is saved in files named SEALED: they hold the twist and must not be read by anybody before step 2 is done. This program prints names and times, never a value.
Exit codes: 0 done; 2 refused; 4 a branch was killed from outside; 5 program error, or a replay or zero branch not equal to its record; 7 a file could not be saved.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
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
import aim_hand  # noqa: E402
import press_files as F  # noqa: E402
import press_replay as J  # noqa: E402

PLAN, TOUR = HERE / "aim_plan.json", "seq_tour_aim.py"
TABLES = {"step1": HERE / "aim_table.json", "step2": HERE / "aim_table_step2.json"}          # step 1 with its trial; step 2 (P-246). Same rule, same fixed numbers
CALIB = "third_party_cad/robot/generated/xarm7_g2_1305+_gripper_calibration.json"
DONE, REFUSED, KILLED, BROKEN, NOT_SAVED = J.DONE, J.REFUSED, J.KILLED, J.BROKEN, J.NOT_SAVED
RECEIVE = ("T1", "R1", "R2", "R3", "R4", "R5", "R6")
NEXT = ("Z", "P1", "H1", "H2", "H3", "H4", "H5", "H6")
TURN = ("Z", "TP", "TA", "TURN", "TR")


def plan() -> dict:
    return json.loads(PLAN.read_bytes())


def job_of(name: str) -> dict:
    """The job with its rows of its angle table."""
    j = dict(plan()["jobs"][name])
    j["table"] = TABLES["step2" if name.startswith("step2_") else "step1"]
    table = json.loads(j["table"].read_bytes())
    j["rows"] = [next(r for r in table["rows"] if (r["tour"], r["tag"]) == (j["tour"], t)) for t in j["tags"]]
    return j


def stored_sum(table: Path) -> str:
    return table.with_suffix(".sha256").read_text().split()[0]


def die_with(parent: int) -> None:
    """The kernel ends this process when ``parent`` ends, however it ends. On 2026-12-24 a killed launcher left a replay behind."""
    ctypes.CDLL(None, use_errno=True).prctl(1, int(signal.SIGKILL), 0, 0, 0)               # PR_SET_PDEATHSIG; not handed down by fork, so every branch asks for itself
    if os.getppid() != parent:
        os._exit(KILLED)


def name_of(tag: str, cell: str) -> str:
    return f"SEALED_{tag}__{cell}"


class Director:
    """Stands in the tour as ``AIM``."""

    def __init__(self, rows: list, cells: list, same, folder: Path, about: dict, whole_same=None, fork=os.fork, leave=os._exit):
        self.rows, self.cells, self.same, self.folder, self.about, self.whole_same, self.fork, self.leave = {r["receive"]: r for r in rows}, cells, same, folder, about, whole_same, fork, leave
        self.role, self.h, self.now, self.identity, self.passed = "replay", None, None, {}, []
        self.places, self.logs = ({}, {}, {}), {"turns": {}, "handoffs": {}, "carries": {}}

    def audit(self, h, phases, poses, pose_t, turns, handoffs, carries) -> None:
        """Called once, before the first operation: what the tour writes down, for comparing and saving. ``hand`` uses none of it."""
        self.h, self.places, self.logs = h, (phases, poses, pose_t), {"turns": turns, "handoffs": handoffs, "carries": carries}

    def hand(self, k, p, R, centre) -> tuple:
        """The controller's part: the planned hand pose, turned only in a branch, at its own receive, by the fixed angle."""
        if self.role != "branch" or k != self.now["k"]:
            return p, R
        return aim_hand.turned(p, R, centre, self.now["hand_deg"])

    def before_receive(self, k) -> None:
        h, audit = self.h, self.places
        if self.role == "branch" or k not in self.rows:
            return
        row = self.rows[k]
        self.identity[row["tag"]] = c = self.same(h, row["tag"], audit)
        if not c["same"]:
            print(f"the replay is NOT equal to its record before receive {k}", flush=True)
            self.leave(BROKEN)
        for cell in self.cells:
            sys.stdout.flush()
            sys.stderr.flush()
            me = os.getpid()
            pid = self.fork()
            if pid == 0:
                die_with(me)
                self.role = "branch"
                self.now = {"k": k, "tag": row["tag"], "cell": cell, "hand_deg": [0.0, 0.0, 0.0] if cell == "zero" else row["hand_deg"], "t0": float(h.d.time), "row0": len(h.trace), "first": len(audit[0]) - 1,
                            "online0": len(h.mon.online), "wall0": time.perf_counter()}
                return
            code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
            if code != DONE:
                print(f"branch {row['tag']} {cell}: ended with {code}; nothing further is simulated", flush=True)
                self.leave(KILLED if code < 0 else code)
            print(f"branch {row['tag']} {cell}: complete", flush=True)
        self.passed.append(k)
        if set(self.passed) == set(self.rows):
            raise J.StopTour("last branch point")

    def after_b_receive(self, k, stop) -> None:
        if self.role == "branch" and k > self.now["k"]:
            self.end(self.places, self.logs, stop)

    def end(self, audit, logs, stop=None, failed: str | None = None) -> None:
        """A branch saves everything, reads it back, ends. ``stop``: the tour's own reason for a safe stop."""
        n, name = self.now, name_of(self.now["tag"], self.now["cell"])
        try:
            phases, poses, pose_t = audit
            keep = [] if failed else list(phases)[n["first"]:]
            pose = {p: {"t": pose_t.get(p), **{s: {"p_mm": [float(v) * 1e3 for v in poses[p][s][0]], "R": np.asarray(poses[p][s][1], float).tolist()} for s in ("A", "B")}} for p in keep if p in poses}
            k, sim = n["k"], self.h.arm.sim
            identical = None
            if n["cell"] == "zero" and failed is None:
                identical = bool(self.whole_same(self.h))
                if not identical:
                    print(f"branch {n['tag']} zero: NOT equal to the record", flush=True)
                    self.leave(BROKEN)
            F.save(self.folder, name, {**self.about, "receive": k, "tag": n["tag"], "cell": n["cell"], "hand_deg": n["hand_deg"], "start": keep[0] if keep else None, "phases": {p: phases[p] for p in keep}, "poses": pose, "stop": stop, "failed": failed,
                                       "turn": logs["turns"].get(n["tag"]), "handoffs": {str(q): logs["handoffs"].get(q) for q in (k, k + 1) if q in logs["handoffs"]}, "carries": logs["carries"], "online": self.h.mon.online[n["online0"]:],
                                       "identity": self.identity.get(n["tag"]), "equal_to_the_record_to_the_end": identical, "sim_s": float(self.h.d.time) - n["t0"], "wall_s": time.perf_counter() - n["wall0"],
                                       "violations": list(getattr(sim, "violations", []) or []), "numerical_failures": list(getattr(sim, "numerical_failures", []) or [])},
                   {"trace": np.array(self.h.trace, dtype=float)[n["row0"]:]})
            lack = lacks(self.folder, name)
        except Exception as e:  # noqa: BLE001  (an unsaved branch stops everything, whatever the reason)
            print(f"{name}: error while saving: {where(e)}", flush=True)
            lack = ["an error while saving"]
        if lack:
            print(f"{name}: NOT SAVED: {'; '.join(lack)}", flush=True)
        sys.stdout.flush()
        sys.stderr.flush()
        self.leave(NOT_SAVED if lack else DONE)


def where(e: BaseException) -> str:
    """Kind and place of an error, without its text: the text could hold a value."""
    return f"{type(e).__name__} in " + " < ".join(f"{Path(f.filename).name}:{f.lineno}" for f in reversed(traceback.extract_tb(e.__traceback__)[-4:]))


def lacks(folder: Path, name: str) -> list[str]:
    """What is missing in a branch's files; names only. A simulation that came apart, or a tour that stopped itself, is complete as far as it went."""
    try:
        r, z = F.load(folder, name)
    except Exception as e:  # noqa: BLE001
        return [f"{name}: {type(e).__name__}"]
    if r.get("failed"):
        return []
    k, tag, out = r.get("receive"), r.get("tag"), []
    if not isinstance(k, int) or not isinstance(tag, str):
        return ["receive or turn"]
    names = [f"{p}_{k}" for p in RECEIVE]
    if not r.get("stop"):
        names += [f"{p}_{tag}" for p in TURN]
        if r.get("ended") != "with the tour":
            names += [f"{p}_{k + 1}" for p in NEXT if p != "Z"]
    P = {**(r.get("phases") or {})}
    if f"H6_{k + 1}#2" in P:
        P.setdefault(f"H6_{k + 1}", {})
    for n in names:
        if n not in P:
            out.append(f"phase {n}")
        for s in ("A", "B"):
            p = (r.get("poses") or {}).get(n, {}).get(s, {})
            if not (F._finite(p.get("p_mm")) and np.shape(p.get("R")) == (3, 3) and F._finite(p.get("R"))):
                out.append(f"place of the cube in hand {s} after {n}")
    if not r.get("stop"):
        m = (r.get("turn") or {}).get("move")
        out += [f"turn: {q}" for q in ("core_rot_deg", "nontarget_drift_deg", "core_slip_mm", "turn_error_deg") if not (isinstance(m, dict) and F._finite(m.get(q)))]
        if r.get("ended") != "with the tour" and not ((r.get("handoffs") or {}).get(str(k + 1)) or {}).get("A7d"):
            out.append("release check of the next handoff")
        if r.get("ended") != "with the tour" and not r.get("online"):
            out.append("receive checks of the next handoff")
    t = z.get("trace")
    if t is None or t.ndim != 2 or t.shape[1] != F.TRACE_COLS or not len(t) or not np.isfinite(t[:, [0, 3, 4, 5, 6, 17, 18]]).all():
        out.append("trace")
    if not F._finite(r.get("sim_s")) or not (r.get("identity") or {}).get("same") or not F._finite(r.get("hand_deg")) or (r.get("cell") == "zero") != (r.get("equal_to_the_record_to_the_end") is True):
        out.append("sim_s, identity or angle")
    return out


def table_ok(code: Path) -> list[str]:
    """The tables on disk are the ones that D10, PR2 and the plans give, and have their stored checksums."""
    import aim_table
    import aim_table_step2
    bad = []
    for table, make in ((TABLES["step1"], aim_table.make), (TABLES["step2"], aim_table_step2.make)):
        data = table.read_bytes()
        if aim_table.as_bytes(make(code)) != data:
            bad.append(f"{table.name} is not what its program makes")
        if hashlib.sha256(data).hexdigest() != stored_sum(table):
            bad.append(f"{table.name} does not have the stored checksum")
    return bad


def ledger_ok(base: Path, tour: str) -> list[str]:
    """The record and its two arrays against round 3's own ledger."""
    line = [e for e in map(json.loads, (base / "run/results/LEDGER.txt").read_text(encoding="utf-8").splitlines()) if e["tid"] == tour]
    if len(line) != 1:
        return [f"{tour}: not exactly one line in the ledger"]
    want = {f"{tour}.json": line[0]["sha256"], **{f"{tour}.{k}.npz": v for k, v in line[0]["arrays"].items()}}
    return [f"{f}: missing or not as in the ledger" for f, h in want.items() if not (base / "run/results/PR3" / f).is_file() or hashlib.sha256((base / "run/results/PR3" / f).read_bytes()).hexdigest() != h]


def run(a) -> int:
    code, out = Path(a.code).resolve(), Path(a.out).resolve()
    j, folder = job_of(a.job), out / a.job
    if folder.exists():
        print(f"REFUSED: {folder.name} exists")
        return REFUSED
    if hashlib.sha256(j["table"].read_bytes()).hexdigest() != stored_sum(j["table"]):
        print("REFUSED: the angle table does not have the stored checksum")
        return REFUSED
    st = J.tour_module(code, TOUR)
    if not str(Path(st.TA.__file__).resolve()).startswith(str(code)):
        print("REFUSED: the robot program does not come from the checked folder")
        return REFUSED
    R = J.replay_tools(code, j["round"])
    trials = {t["tid"]: t for t in json.loads((code / "experiments/E9_scored_g4" / J.FOLDER[j["round"]] / "trials.json").read_bytes())["trials"]}
    t, record = trials[j["tour"]], json.loads((R.REC_DIR / f"{j['tour']}.json").read_bytes())
    prov, mods = R.artifact_check(t["plan"]), R.module_check()
    if mods["differs"] or prov["artifacts_differ"] or prov["env_differs"] or not R.sha256(code / t["plan"]) == record["plan_sha256"] == j["rows"][0]["plan_sha256"] or t["fault"] is not None or t["scored"] or t["hold"] != "c1":
        print("REFUSED: program files, inputs, versions, tour or plan are not those of round 3")
        return REFUSED

    def whole_same(h) -> bool:
        c = R.compare(h, [str(x) for x in st.HO.PHASES], j["tour"])
        return bool(c.get("trace_identical") and c.get("signals_identical"))
    about = {"job": a.job, "round": j["round"], "tour": j["tour"], "unscored": True, "plan_sha256": record["plan_sha256"], "table_sha256": stored_sum(j["table"]), "SEALED": "holds the twist; not to be read before step 2 is done"}
    st.AIM = d = Director(j["rows"], j["cells"], J.same_as_record(R, st, j["tour"], record), folder, about, whole_same)
    st.reset_phase()
    try:
        rec, arrays = st.scored_tour(seed=t["seed"], hold=t["hold"], plan_path=str(code / t["plan"]))
        if d.role != "branch":
            print("the tour ended before the last branch point")
            return BROKEN
        finish_at_the_end(d, rec, arrays)
    except J.StopTour:
        print("replay ended at the last branch point", flush=True)
        F.write(folder / "replay.json", (json.dumps(F.plain({**{k: about[k] for k in ("job", "round", "tour", "table_sha256")}, "equal_before": {k: v["same"] for k, v in d.identity.items()}, "receives": d.passed,
                                                             "modules": {k: (v if k == "differs" else len(v)) for k, v in mods.items()}, "inputs": {k: prov[k] for k in ("artifacts_checked", "artifacts_differ", "env_differs")}}), indent=1) + "\n").encode())
        return DONE
    except Exception as e:  # noqa: BLE001
        if d.role == "branch" and type(e).__name__ in J.SELF_FAILED:                      # with the aim on, a simulation that comes apart is a result
            d.end(({}, {}, {}), {"turns": {}, "handoffs": {}, "carries": {}}, failed=type(e).__name__)
        print(f"program error: {where(e)}", flush=True)
        sys.stdout.flush()
        if d.role == "branch":
            os._exit(BROKEN)
        return BROKEN
    finally:
        try:
            st.TR.MagnetSystem.uninstall()
        except Exception:  # noqa: BLE001
            pass
    return BROKEN


def finish_at_the_end(d: Director, rec: dict, arrays: dict) -> None:
    """A branch whose tour stopped itself before the next handoff was over (or had none): what the tour returns is saved in the same form."""
    n, stop = d.now, rec.get("safe_stop")
    pe = rec["phase_end_core_pose"]
    d.about = {**d.about, "ended": "with the tour" if not stop else "by a safe stop"}
    poses = {p: {s: (np.array(v[s]["p_mm"]) * 1e-3, np.array(v[s]["R"])) for s in ("A", "B")} for p, v in pe.items()}
    d.end((rec["phases"], poses, {p: v["t"] for p, v in pe.items()}), {"turns": rec["turn_logs"], "handoffs": rec["handoff_logs"], "carries": rec["carry_logs"]}, stop=stop and stop.get("reason"))


def dry(a) -> int:
    """All inputs without MuJoCo: program files, records, versions, the angle table made again, the plan of jobs."""
    sys.modules.setdefault("mujoco", None)
    code, bad, n = Path(a.code).resolve(), [], 0
    for path, sha in J.blobs().items():
        ok = (code / path).is_file()
        n += ok
        if not ok or J.blob((code / path).read_bytes()) != sha:
            bad.append(f"not round 3's version: {path}")
    new = J.inserted((HERE / TOUR).read_text(encoding="utf-8"), (code / J.FROZEN).read_text(encoding="utf-8"))
    if new is None or len(new) != 9:
        bad.append(f"{TOUR} is not the frozen file with nine lines added")
    bad += table_ok(code)
    base = code / "experiments/E9_scored_g4" / J.FOLDER["PR3"]
    man = json.loads((base / "run/results/MANIFEST.json").read_bytes())
    bad += [f"input differs: {x}" for x, h in man["artifacts"].items() if not (code / x).is_file() or hashlib.sha256((code / x).read_bytes()).hexdigest() != h]
    from importlib.metadata import version
    now = {"numpy": np.__version__, "scipy": version("scipy"), "mujoco": version("mujoco"), "python": ".".join(map(str, sys.version_info[:3]))}
    bad += [f"{k} was {man['environment'].get(k)}, is {v}" for k, v in now.items() if str(man["environment"].get(k)) != v]
    if not (code / CALIB).is_file():
        bad.append("the gripper's calibration is missing")
    for name in plan()["jobs"]:
        j = job_of(name)
        rec = json.loads((base / "run/results/PR3" / f"{j['tour']}.json").read_bytes())
        if any(r["plan_sha256"] != rec["plan_sha256"] or r["tag"] not in rec["turn_logs"] or f"T1_{r['receive']}" not in rec["phases"] for r in j["rows"]) or rec["hold"] != "c1" or rec["fault"]:
            bad.append(f"{name}: plan, turns or receives do not fit the record")
        bad += [f"{name}: {x}" for x in ledger_ok(base, j["tour"])]
    print(f"program files compared: {n}; jobs: {len(plan()['jobs'])}; records as in round 3's ledger: {'no' if any('as in the ledger' in b or 'line in the ledger' in b for b in bad) else 'yes'}; angle tables made again from D10 and PR2: {'the same' if not any('aim_table' in b for b in bad) else 'NOT the same'}")
    print("DRY RUN: " + ("all inputs ready" if not bad else "NOT READY:\n  " + "\n  ".join(bad[:40])))
    return REFUSED if bad else DONE


def load(a) -> int:
    """As far as ``run`` can go without a step."""
    import mujoco

    def no_step(*_a, **_k):
        raise RuntimeError("no simulation step here")
    mujoco.mj_step = mujoco.mj_step1 = mujoco.mj_step2 = no_step
    code = Path(a.code).resolve()
    st = J.tour_module(code, TOUR)
    R = J.replay_tools(code, "PR3")
    mods, prov = R.module_check(), R.artifact_check(next(iter(json.loads(R.MANIFEST.read_bytes())["artifacts"])))
    bad = mods["differs"] + prov["artifacts_differ"] + prov["env_differs"] + ([] if st.AIM is None and callable(st.scored_tour) else ["the tour program lacks something"])
    print(f"{len(mods['identical_to_pilot_commit']) + len(mods['identical_after_crlf_to_lf'])} loaded files as in round 3's commit, others {mods['not_in_pilot_commit']}; {prov['artifacts_checked']} inputs as in the manifest")
    print("LOADED" if not bad else "NOT READY: " + "; ".join(bad))
    return REFUSED if bad else DONE


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    for x in ("--job", "--code", "--out"):
        r.add_argument(x, required=True)
    for name in ("dry", "load"):
        sub.add_parser(name).add_argument("--code", required=True)
    a = ap.parse_args()
    return {"run": run, "dry": dry, "load": load}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
