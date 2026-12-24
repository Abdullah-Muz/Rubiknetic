"""D62, pressing (P): one recorded tour replayed once, with a pressed copy branching off before each chosen turn; or one whole tour with the pressing before every turn (PROPOSAL; UNSCORED; development; never run, 2026-12-24).

  python -B press_replay.py run --job NAME --code CODE --out DIR       started by press_launch.py only
  python -B press_replay.py dry --code CODE                            every input, without MuJoCo
  python -B press_replay.py load --code CODE                           loads the real tour program and builds every setting with its real constants; a simulation step raises an error

CODE: a checkout with the frozen controller files of round 3 (49cac47f) and the robot model, only read. The tour program is ``seq_tour_press.py`` of this folder, run as if it lay in CODE's place.
A branch is a copy of the whole process (``os.fork``, as in D51 and in P-233's test): simulation, controller and noise continue from the same bits. The branch point is the call ``PRESS.before_turn``: after the
controller has placed its estimate anew (phase ``Z_t..``), before arm B's first motion for the pressing. Before every branch the replay must equal its record bit for bit.
A branch ends after arm B has left again (phase ``TR``), saves, reads its files back and ends. Then the next one starts; the replay itself goes on without pressing and ends at the last branch point.
Exit codes: 0 done; 2 refused; 4 a branch was killed from outside; 5 program error or replay not equal to its record; 7 a file could not be saved.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
import traceback
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import press_files as F  # noqa: E402

PLAN = HERE / "press_plan.json"
FROZEN = "experiments/D28_g4_planner/seq_tour.py"
FOLDER = {"PR2": "pilot_r2", "PR3": "pilot_r3"}
DONE, REFUSED, KILLED, BROKEN, NOT_SAVED = 0, 2, 4, 5, 7
SELF_FAILED = ("NumericalFailure",)            # the simulation itself came apart: a result of the pressing, not of the program


class StopTour(BaseException):
    """Ends the replay at the last branch point; not an Exception, so no handler in the tour catches it."""


def plan() -> dict:
    return json.loads(PLAN.read_bytes())


def inserted(new: str, old: str) -> list[str] | None:
    """The lines of ``new`` that are not in ``old``, if ``new`` is ``old`` with whole lines added and nothing else; otherwise None."""
    a, b, out = old.splitlines(), new.splitlines(), []
    i = 0
    for line in b:
        if i < len(a) and line == a[i]:
            i += 1
        else:
            out.append(line)
    return out if i == len(a) else None


def blob(data: bytes) -> str:
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def blobs() -> dict:
    return {p: s for s, p in (line.split("\t", 1) for line in (HERE / "press_blobs_49cac47f.tsv").read_text(encoding="utf-8").splitlines())}


def tour_module(code: Path):
    """``seq_tour_press.py`` as the module ``seq_tour``, with the place of the frozen file, so that its neighbours come from CODE."""
    text = (HERE / "seq_tour_press.py").read_bytes()
    old = (code / FROZEN).read_bytes()
    if blob(old) != blobs()[FROZEN]:
        raise SystemExit(f"REFUSED: {code / FROZEN} is not round 3's version")
    if inserted(text.decode(), old.decode().replace("\r\n", "\n")) is None:
        raise SystemExit("REFUSED: seq_tour_press.py is not the frozen file with lines added")
    m = types.ModuleType("seq_tour")
    m.__file__ = str(code / FROZEN)
    sys.modules["seq_tour"] = m
    exec(compile(text, str(HERE / "seq_tour_press.py"), "exec"), m.__dict__)
    return m


def replay_tools(code: Path, rd: str):
    """D41's bit-for-bit comparison and its check of modules and inputs, pointed at the round's records."""
    spec = importlib.util.spec_from_file_location("d41_replay", code / "experiments/D41_rca_replay/replay.py")
    R = importlib.util.module_from_spec(spec)
    sys.modules["d41_replay"] = R
    spec.loader.exec_module(R)
    results = code / "experiments/E9_scored_g4" / FOLDER[rd] / "run/results"
    R.REPO, R.REC_DIR, R.MANIFEST, R.BLOBS = code, results / rd, results / "MANIFEST.json", HERE / "press_blobs_49cac47f.tsv"
    return R


class Director:
    """Stands in the tour as ``PRESS``. ``cells``: setting per branch; ``tags``: the turns to branch at, or None for the pressing before every turn of the tour itself."""

    def __init__(self, make, cells: list, tags: list | None, with_turn: bool, same, folder: Path, about: dict, fork=os.fork, leave=os._exit):
        self.make, self.cells, self.tags, self.with_turn, self.same, self.folder, self.about = make, cells, tags, with_turn, same, folder, about
        self.fork, self.leave = fork, leave
        self.role, self.press, self.h, self.identity, self.seen, self.now = "replay", None, None, None, [], None
        if tags is None:
            self.press = make(cells[0])

    # what the tour asks for
    def describe(self) -> dict:
        return {"tags": self.tags, "with_turn": self.with_turn, "cells": self.cells, "press": self.press.describe() if self.press else None}

    @property
    def log(self) -> dict:
        return self.press.log if self.press else {}

    def before_turn(self, control: tuple, audit: tuple) -> None:
        tag, arm, h = control[:3]
        self.h, self.seen = h, self.seen + [tag]
        if self.role != "replay":
            raise RuntimeError(f"a second turn ({tag}) in a branch")
        if self.tags is None:
            if self.identity is None:
                self.identity = self._compare(tag, audit)
            self.press.before_turn(*control)
            return
        if tag not in self.tags:
            return
        self.identity = self._compare(tag, audit)
        for cell in self.cells:
            sys.stdout.flush()
            sys.stderr.flush()
            pid = self.fork()
            if pid == 0:
                self.role, self.press = "branch", self.make(cell)
                self.now = {"tag": tag, "cell": cell, "t0": float(h.d.time), "row0": len(h.trace), "start": list(audit[0])[-1], "wall0": time.perf_counter(), "audit": audit}
                self.press.before_turn(*control)
                if not self.with_turn:
                    self.end(None)
                return
            code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
            if code != DONE:
                print(f"branch {tag} {cell['name']}: ended with {code}; nothing further is simulated", flush=True)
                self.leave(KILLED if code < 0 else code)
            print(f"branch {tag} {cell['name']}: complete", flush=True)
        if tag == [t for t in self.tags][-1]:
            raise StopTour("last branch point")

    def after_turn(self, tag, out, audit) -> None:
        if self.role == "branch":
            self.now["audit"] = audit
            self.end(out)

    def _compare(self, tag: str, audit: tuple) -> dict:
        out = self.same(self.h, tag, audit)
        if not out["same"]:
            print(f"the replay is NOT equal to its record before {tag}: {json.dumps(F.plain(out))[:600]}", flush=True)
            self.leave(BROKEN)
        return out

    # a branch saves, reads back, ends
    def end(self, turn, failed: str | None = None) -> None:
        n, name = self.now, f"{self.now['tag']}__{self.now['cell']['name']}"
        phases, poses, pose_t = n["audit"]
        keep = [k for k in phases if k == n["start"] or k.rsplit("_", 1)[-1] == n["tag"]]
        try:
            pose = {k: {"t": pose_t.get(k), **{s: {"p_mm": [float(v) * 1e3 for v in poses[k][s][0]], "R": np.asarray(poses[k][s][1], float).tolist()} for s in ("A", "B")}} for k in keep if k in poses}
            arm = self.h.arm
            F.save(self.folder, name, {**self.about, "tag": n["tag"], "cell": n["cell"], "with_turn": self.with_turn, "start": n["start"], "phases": {k: phases[k] for k in keep}, "poses": pose,
                                       "log": self.press.log.get(n["tag"]), "press": self.press.describe(), "turn": turn, "failed": failed, "identity": self.identity,
                                       "sim_s": float(self.h.d.time) - n["t0"], "wall_s": time.perf_counter() - n["wall0"], "violations": list(getattr(arm.sim, "violations", []) or []),
                                       "numerical_failures": list(getattr(arm.sim, "numerical_failures", []) or [])},
                   {"trace": np.array(self.h.trace, dtype=float)[n["row0"]:]})
            lack = F.lacks(self.folder, name)
        except Exception:  # noqa: BLE001  (an unsaved branch stops everything, whatever the reason)
            traceback.print_exc()
            lack = ["an error while saving"]
        if lack:
            print(f"{name}: NOT SAVED: {'; '.join(lack)}", flush=True)
        sys.stdout.flush()
        sys.stderr.flush()
        self.leave(NOT_SAVED if lack else DONE)


def same_as_record(R, st, tid: str, record: dict):
    """The comparison before a branch: trace and sensor samples bit for bit so far, and the cube's place at the end of the last phase as recorded (unrounded)."""
    def same(h, tag, audit) -> dict:
        c = R.compare(h, [str(x) for x in st.HO.PHASES], tid)
        last = list(audit[0])[-1]
        rec = record["phase_end_core_pose"].get(last, {}).get("A", {})
        p, Rm = audit[1][last]["A"]
        place = rec.get("R") == [[float(x) for x in row] for row in Rm] and rec.get("p_mm") == [float(x) * 1e3 for x in p]
        return {"same": bool(c.get("trace_identical") and c.get("signals_identical") and place), "before": tag, "last_phase": last, "place": place, "first_mismatch": c.get("first_mismatch"),
                "rows": c.get("trace_rows_replayed")}
    return same


def job_of(name: str, out: Path) -> dict:
    p = plan()
    j = dict(p["jobs"][name])
    if j["cells"] == "all":
        j["cells"] = p["cells"]
    else:
        if j["cells"] == "chosen":
            chosen = json.loads((out / "CHOSEN.json").read_bytes())
            if chosen.get("plan_sha256") != hashlib.sha256(PLAN.read_bytes()).hexdigest():
                raise SystemExit("REFUSED: CHOSEN.json belongs to another version of press_plan.json")
            j["cells"] = chosen["name"]
        j["cells"] = [c for c in p["cells"] if c["name"] == j["cells"]]
        if len(j["cells"]) != 1:
            raise SystemExit("REFUSED: the setting is not in press_plan.json")
    return j


def constants(st) -> dict:
    return {"calib": st.LY.calib(), "close_rate": st.H.CLOSE_RATE, "drive_max": st.bm.DRIVE_RANGE[1], "approach": float(st.APPROACH), "depth": st.HO.HOLDS["straddle"]}


def load(a) -> int:
    """As far as ``run`` can go without a step."""
    import mujoco

    def no_step(*_a, **_k):
        raise RuntimeError("no simulation step here")
    mujoco.mj_step = mujoco.mj_step1 = mujoco.mj_step2 = no_step
    code, p = Path(a.code).resolve(), plan()
    st = tour_module(code)
    import press_hooks as H
    names = [H.Press(c, p["fixed"], constants(st)).describe()["name"] for c in p["cells"]]
    bad = []
    for rd in FOLDER:
        R = replay_tools(code, rd)
        mods, prov = R.module_check(), R.artifact_check(next(iter(json.loads(R.MANIFEST.read_bytes())["artifacts"])))
        bad += [f"{rd}: {x}" for x in mods["differs"] + prov["artifacts_differ"] + prov["env_differs"]]
        print(f"{rd}: {len(mods['identical_to_pilot_commit']) + len(mods['identical_after_crlf_to_lf'])} loaded files as in round 3's commit, others {mods['not_in_pilot_commit']}; {prov['artifacts_checked']} inputs as in the manifest")
    if st.PRESS is not None or not callable(st.scored_tour) or not hasattr(st.TR, "MagnetSystem"):
        bad.append("the tour program lacks something")
    print(f"settings built: {names}")
    print("LOADED" if not bad else "NOT READY: " + "; ".join(bad))
    return REFUSED if bad else DONE


def run(a) -> int:
    code, out = Path(a.code).resolve(), Path(a.out).resolve()
    j, fixed = job_of(a.job, out), plan()["fixed"]
    folder = out / a.job
    if folder.exists():
        print(f"REFUSED: {folder} exists")
        return REFUSED
    st = tour_module(code)
    if st.TA.__file__ and not str(Path(st.TA.__file__).resolve()).startswith(str(code)):
        raise SystemExit(f"REFUSED: {st.TA.__file__} is not from {code}")
    import press_hooks as H
    R = replay_tools(code, j["round"])
    trials = {t["tid"]: t for t in json.loads((code / "experiments/E9_scored_g4" / FOLDER[j["round"]] / "trials.json").read_bytes())["trials"]}
    t, record = trials[j["tour"]], json.loads((R.REC_DIR / f"{j['tour']}.json").read_bytes())
    prov, mods = R.artifact_check(t["plan"]), R.module_check()
    if mods["differs"] or prov["artifacts_differ"] or prov["env_differs"] or R.sha256(code / t["plan"]) != record["plan_sha256"] or t["fault"] is not None or t["scored"] or t["hold"] != "c1":
        print(f"REFUSED: modules {mods['differs']}, inputs {prov['artifacts_differ']}, versions {prov['env_differs']}, or the wrong tour or plan")
        return REFUSED
    env = constants(st)
    about = {"job": a.job, "round": j["round"], "tour": j["tour"], "unscored": True, "plan_sha256": record["plan_sha256"]}
    st.PRESS = d = Director(lambda cell: H.Press(cell, fixed, env), j["cells"], j.get("tags"), j.get("with_turn", True), same_as_record(R, st, j["tour"], record), folder, about)
    st.reset_phase()
    try:
        rec, arrays = st.scored_tour(seed=t["seed"], hold=t["hold"], plan_path=str(code / t["plan"]))
        if d.tags is not None:
            print("the tour ended before the last branch point")
            return BROKEN
        F.save(folder, "tour", {**rec, **about, "identity": d.identity, "failed": None, "cell": j["cells"][0]}, {"tr": arrays["trace"]["tr"], "phases": arrays["trace"]["phases"]})
    except StopTour as e:
        print(f"replay ended: {e}", flush=True)
        F.write(folder / "replay.json", (json.dumps(F.plain({**about, "identity": d.identity, "turns_passed": d.seen, "modules": {k: (v if k == "differs" else len(v)) for k, v in mods.items()}, "inputs": prov}), indent=1) + "\n").encode())
        return DONE
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        if type(e).__name__ in SELF_FAILED and d.press is not None:                       # with the pressing on, a simulation that comes apart is a result
            why = f"{type(e).__name__}: {e}"[:300]
            if d.role == "branch":
                d.end(None, failed=why)
            F.save(folder, "tour", {**about, "failed": why, "identity": d.identity, "cell": j["cells"][0]}, {"tr": np.array(d.h.trace, dtype=float)})
            return DONE
        if d.role == "branch":
            sys.stdout.flush()
            os._exit(BROKEN)
        return BROKEN
    finally:
        try:
            st.TR.MagnetSystem.uninstall()
        except Exception:  # noqa: BLE001
            pass
    lack = F.lacks_tour(folder)
    print("tour: " + ("complete" if not lack else "NOT SAVED: " + "; ".join(lack)), flush=True)
    return NOT_SAVED if lack else DONE


def dry(a) -> int:
    """Files, versions and the plan of jobs against the records; MuJoCo stays out."""
    sys.modules.setdefault("mujoco", None)
    code, bad, p, B = Path(a.code).resolve(), [], plan(), blobs()
    n = 0
    for path, sha in B.items():
        if (code / path).is_file():
            n += 1
            if blob((code / path).read_bytes()) != sha:
                bad.append(f"differs from round 3's commit: {path}")
        else:
            bad.append(f"missing: {path}")
    if inserted((HERE / "seq_tour_press.py").read_text(encoding="utf-8"), (code / FROZEN).read_text(encoding="utf-8")) is None:
        bad.append("seq_tour_press.py is not the frozen file with lines added")
    for rd, folder in FOLDER.items():
        man = json.loads((code / "experiments/E9_scored_g4" / folder / "run/results/MANIFEST.json").read_bytes())
        bad += [f"{rd} input differs: {x}" for x, h in man["artifacts"].items() if not (code / x).is_file() or hashlib.sha256((code / x).read_bytes()).hexdigest() != h]
        from importlib.metadata import version
        now = {"numpy": np.__version__, "scipy": version("scipy"), "mujoco": version("mujoco"), "python": ".".join(map(str, sys.version_info[:3]))}
        bad += [f"{rd}: {k} was {man['environment'].get(k)}, is {v}" for k, v in now.items() if str(man["environment"].get(k)) != v]
    for name, j in p["jobs"].items():
        base = code / "experiments/E9_scored_g4" / FOLDER[j["round"]]
        rec = json.loads((base / "run/results" / j["round"] / f"{j['tour']}.json").read_bytes())
        t = next(x for x in json.loads((base / "trials.json").read_bytes())["trials"] if x["tid"] == j["tour"])
        if hashlib.sha256((code / t["plan"]).read_bytes()).hexdigest() != rec["plan_sha256"] or rec["hold"] != "c1" or t["fault"] or t["scored"]:
            bad.append(f"{name}: wrong plan or tour")
        if [x for x in (j.get("tags") or []) if x not in rec["turn_logs"]] or list(j.get("tags") or []) != [x for x in rec["turn_logs"] if x in (j.get("tags") or [])]:
            bad.append(f"{name}: turns {j['tags']} are not turns of the record in this order")
        bad += [f"{name}: {x} missing" for x in (".trace.npz", ".signals.npz") if not (base / "run/results" / j["round"] / f"{j['tour']}{x}").is_file()]
    print(f"program files compared: {n}; jobs: {len(p['jobs'])}")
    print("DRY RUN: " + ("all inputs ready" if not bad else "NOT READY:\n  " + "\n  ".join(bad[:40])))
    return REFUSED if bad else DONE


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--job", required=True)
    r.add_argument("--code", required=True)
    r.add_argument("--out", required=True)
    for name in ("dry", "load"):
        sub.add_parser(name).add_argument("--code", required=True)
    a = ap.parse_args()
    return {"run": run, "dry": dry, "load": load}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
