"""D62 (UNSCORED; DIAGNOSTIC ONLY; prepared 2026-12-24; one start failed while SAVING, see the page, section 10; no result was read): how much of a large twist goes away when the cube lies straight in arm A's grip?

Fourth version: only the saving, the order and the checks of files changed. Runs D51's prepared program ``x_t18_variants.py`` UNCHANGED (its git blob is checked) on other turns and with more copies. Every edited run sets the
cube's state BY HAND: a counterfactual for diagnosis, never part of an evaluation or a scored path; D51's disclosure text goes into every output.

  python -B straight_cube_tests.py dry      [--turn K]        checks every input and rehearses the saving; MuJoCo is blocked; no run. Writes and removes one small folder
  python -B straight_cube_tests.py run      --turn K          ONE replay: up to the turn once, then the edited copies one after another, then the control
  python -B straight_cube_tests.py check    --turn K          are the files of a finished turn complete and readable? Prints no value
  python -B straight_cube_tests.py analyse                    reads what is there and applies straight_cube_rule.py

K: s28156_t4, s28160_t8, s28154_t4, s28154_t6 = ALL one-layer half turns of PR2 above 1.2 degrees; they give the reading. s28156_t2: a quarter turn, reported beside it.
   x4: PR2 s28151 t18, exactly as D51 prepared it and read by D51's own rule.

Copies made at the turn's start (``os.fork``, D51's way), 2.0 to 2.5 simulated seconds before arm B begins to grip. The cube gets x times its recorded crookedness:
  c5_sq (x = 0, D51's edit), half (0.5), minus_half (-0.5), mirror (-1); control = nothing changed, must repeat the record bit for bit
  only in s28156_t4: zero (the same edit with angle zero, finds program errors) and x6_px (the cube moved by 1e-9 m, D51's X6 edit; reported)

Import: D51's file refuses to be imported unless D51_X_DIAGNOSTIC_IMPORT_OK=1, a switch made for its own tests, so that no scored code can use it. This file is diagnostic
too, sets the switch for itself only, and refuses to be imported in the same way (D62_DIAGNOSTIC_IMPORT_OK=1, for its tests).
"""
from __future__ import annotations

import os
import sys

if __name__ != "__main__" and os.environ.get("D62_DIAGNOSTIC_IMPORT_OK") != "1":
    raise ImportError("straight_cube_tests.py is DIAGNOSTIC ONLY (it edits simulator state): run it as a script")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import dataclasses  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402

RCA = Path("/mnt/c/dev/Rubiknetic_wt_pr2_rca")                       # branch g4-pr2-rca; outputs go to its experiments/D51_pr2_rca/out (not committed)
CODE = Path("/mnt/c/dev/Rubiknetic_wt_pr2_code")                     # detached checkout of the PR2 run commit
X_FILE = RCA / "experiments/D51_pr2_rca/x_t18_variants.py"
X_PRESS = 1.0                                                        # mm; before the turn the pads are already pressed 0.35 to 0.53 mm into the cube, so D51's 0.5 mm would void good edits
X_BLOB = "ac0a267c1a74243bd2225ea4dc6acc1b8f9a83e3"                  # the version on main (49cac47f) and on g4-pr2-rca
REPLAY_BLOB = "41d1312d516bdb0e0c1bd1c78e1229aac452088d"             # D41 replay.py at the PR2 commit

COPIES = ["c5_sq", "half", "minus_half", "mirror"]
HALF = ("s28156_t4", "s28160_t8", "s28154_t4", "s28154_t6")
QUARTER = "s28156_t2"
TURNS = {k: (*k.split("_"), f"D62_{k}", COPIES + (["zero", "x6_px"] if k == "s28156_t4" else [])) for k in (*HALF, QUARTER)}
TURNS["x4"] = ("s28151", "t18", "X4", ["x4_sq"])
FACTOR = {"half": 0.5, "minus_half": 1.5, "mirror": 2.0, "zero": 0.0}   # part of D51's straightening rotation; what stays is (1 - factor) times the crookedness
# fixed before any run, see C5_X4_READINGS_BEFORE_RUN.md; the reading itself is in straight_cube_rule.py
NOT_SAVED = 7                                                        # exit code: a copy could not be saved; everything stops
LONG = 20000                                                         # an array with more numbers is written as shape, type and SHA-256
ZERO, AIM, SETTLED, LOST_N, ENOUGH = 0.05, 0.2, 0.02, 30.0, 3       # degrees, degrees, degrees, newtons, half turns


def blob(path: Path) -> str:
    b = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def load_x(path: Path = X_FILE):
    if blob(path) != X_BLOB:
        raise SystemExit(f"REFUSED: {path} is not the reviewed version {X_BLOB[:8]}")
    before = os.environ.get("D51_X_DIAGNOSTIC_IMPORT_OK")
    os.environ["D51_X_DIAGNOSTIC_IMPORT_OK"] = "1"
    try:
        spec = importlib.util.spec_from_file_location("d51_x_variants", path)
        X = importlib.util.module_from_spec(spec)
        sys.modules["d51_x_variants"] = X
        spec.loader.exec_module(X)
    finally:
        if before is None:
            os.environ.pop("D51_X_DIAGNOSTIC_IMPORT_OK", None)
        else:
            os.environ["D51_X_DIAGNOSTIC_IMPORT_OK"] = before
    extend(X)
    return X


def turned(X, factor: float):
    """D51's ``squared_core`` with ``factor`` times the rotation: 2 makes the crookedness w into -w, 0 leaves it: (1 - factor) w stays."""
    def edit(q_core, angvel_local, R_A):
        Rc = X.quat_to_mat(q_core)
        w, _ = X.lattice_residual(R_A.T @ Rc)
        Rw = R_A @ X.expm_rotvec(-factor * w) @ R_A.T
        q = X.mat_to_quat(Rw @ Rc)
        av = X.quat_to_mat(q).T @ (Rc @ np.asarray(angvel_local, float))
        after, _ = X.lattice_residual(R_A.T @ X.quat_to_mat(q))
        return q, av, {"residual_before_deg": np.degrees(w).tolist(), "residual_after_deg": np.degrees(after).tolist(), "edit_rotation_world_deg": np.degrees(X.rotvec(Rw)).tolist()}
    return edit


def plain(x, above: tuple = ()):
    """Anything as what JSON knows. D51's program saves with ``default=float``, which fails for every object that is no number; the turn's own result holds an ``Observation``
    (two_arm.py line 833), because the replay stops before the tour takes it out (seq_tour.py line 986). Numbers stay the same to the last bit; nothing raises."""
    if x is None or isinstance(x, (bool, str)):
        return x
    if isinstance(x, (int, float)):
        return x if type(x) in (int, float) else float(x) if isinstance(x, float) else int(x)
    if isinstance(x, np.generic):
        return plain(x.item(), above) if not isinstance(x.item(), np.generic) else str(x)
    if id(x) in above or len(above) > 40:
        return "<seen above>"
    up = (*above, id(x))
    if isinstance(x, np.ndarray):
        return plain(x.tolist(), up) if x.size <= LONG else {"array": list(x.shape), "dtype": str(x.dtype), "sha256": hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()}
    if isinstance(x, dict):
        return {k if isinstance(k, str) else str(plain(k)): plain(v, up) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v, up) for v in x]
    if isinstance(x, (set, frozenset)):
        return [plain(v, up) for v in sorted(x, key=repr)]
    if isinstance(x, (bytes, bytearray)):
        return {"bytes": len(x), "sha256": hashlib.sha256(bytes(x)).hexdigest()}
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        return {"type": type(x).__name__, **{f.name: plain(getattr(x, f.name, None), up) for f in dataclasses.fields(x)}}
    try:
        return {"type": type(x).__name__, "text": str(x)[:300]}
    except Exception:  # noqa: BLE001
        return {"type": type(x).__name__}


def dumps(x, **kw) -> str:
    return json.dumps(plain(x), **{k: v for k, v in kw.items() if k != "default"})


def missing(folder: Path, X) -> list[str]:
    """What is missing or cannot be read in one copy's folder. Names only, never a value."""
    try:
        S = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"summary.json ({type(e).__name__})"]
    if S.get("exception"):
        return []                                            # the simulation itself stopped; that is written down
    out = [k for k in ("role", "stop", "prefix_bit_identity", "modules", "provenance") if k not in S]
    try:
        out += [f"move {k}" for k in ("core_rot_deg", "nontarget_drift_deg") if not np.isfinite(S["moves_after_fork"][-1]["move"][k])]
    except (KeyError, IndexError, TypeError):
        out.append("the turn's own result")
    for f, keys in (("rows.npz", ("t", "phase", "baseA_R", "core_R")), ("grip.npz", ("t_padforces_N", "t_place_in_A_mm", "edit_t"))):
        try:
            with np.load(folder / f) as z:
                out += [f"{f} {k}" for k in keys if k not in z.files or not z[k].size or not np.isfinite(z[k]).all()]
                if f == "rows.npz":
                    out += [f"{f} phase {p}" for p in (X.FORK_PHASE, X.STOP_PHASE_END) if p not in [str(n) for n in z["phase_names"]]]
        except Exception as e:  # noqa: BLE001  (a broken file fails in many ways)
            out.append(f"{f} ({type(e).__name__})")
    return out


def complete(X, key: str, folder: Path | None = None) -> list[str]:
    """After a turn: every copy is there and readable, and the reading can be made from it. What it reads is not returned."""
    folder = folder or X.HERE / "out" / TURNS[key][2]
    X.set_target(key)
    out = [f"{v}: {m}" for v in (*TURNS[key][3], "control") for m in missing(folder / v, X)]
    if not out and key != "x4":
        try:
            json.loads(dumps(read_turn(X, key, folder)))
        except Exception as e:  # noqa: BLE001
            out.append(f"the reading of this turn fails: {type(e).__name__} in {traceback.extract_tb(e.__traceback__)[-1].name}")
    return out


class Children(dict):
    """The exit codes of the copies. The parent enters each one as soon as the copy has ended (D51 line 495); a copy that could not be saved ends everything there."""

    def __init__(self, X, out):
        super().__init__()
        self.X, self.out = X, out

    def __setitem__(self, v, code):
        super().__setitem__(v, code)
        if code == NOT_SAVED or (code > 0 and not (self.out() / v / "summary.json").is_file()):
            print(f"STOPPED: the copy {v} was simulated but could not be saved; nothing further is simulated", flush=True)
            sys.stderr.flush()
            os._exit(NOT_SAVED)


def extend(X) -> None:
    X.json = SimpleNamespace(dumps=dumps, loads=json.loads)              # the only change to D51's saving; its file stays as it is
    X.State.children = Children(X, lambda: X.HERE / "out" / X.FOLDER[X.State.variant_set])
    for key, (tid, turn, folder, variants) in TURNS.items():
        X.TARGET[key], X.FOLDER[key], X.VARIANTS[key] = (tid, turn), folder, list(variants)
    original, finish = X.apply_edit, X.finish

    def apply_edit(v, arm, R):
        if v not in FACTOR:
            return original(v, arm, R)
        factor = FACTOR[v]
        text = f"crookedness of the core in A's frame set to {1 - factor:g} times itself (rigid rotation about the core origin)"
        keep, X.squared_core = X.squared_core, turned(X, factor)
        try:
            log = original("c5_sq", arm, R)
        finally:
            X.squared_core = keep
        log["variant"], log["edit"], log["disclosure"] = v, text, X.DISCLOSURE.format(v=v)
        arm.sim.violations[-1] = f"{log['disclosure']} [{text}, t={log['t']:.4f}]"
        return log

    def finish_and_grip(R, st, out, *rest):
        role = X.State.role
        try:
            rc = finish(R, st, out, *rest)
            h = R.AUD.h
            if h is not None and X.State.fork_t is not None:
                tr = np.array(h.trace, dtype=float)
                np.savez_compressed(out / role / "grip.npz", t_padforces_N=tr[tr[:, 0] > X.State.fork_t - 1.0][:, [0, 3, 4]],
                                    t_place_in_A_mm=tr[tr[:, 0] > X.State.fork_t - 1.0][:, [0, 7, 8, 9]], edit_t=X.State.fork_t)
            lack = [] if role == "parent" else missing(out / role, X)
            if lack and X.rehearsing:
                raise RuntimeError("; ".join(lack))
        except Exception:  # noqa: BLE001  (whatever fails here, an hour of simulation is lost: say so and stop, do not go on to the next copy)
            if X.rehearsing:
                raise
            traceback.print_exc()
            lack = ["an error while saving"]
        if not lack:
            return rc
        print(f"[{role}] NOT SAVED: {'; '.join(lack)}", flush=True)
        if role not in ("parent", "control"):                    # a copy: D51 would only end it after a normal return
            sys.stderr.flush()
            os._exit(NOT_SAVED)
        return NOT_SAVED
    X.apply_edit, X.finish, X.rehearsing = apply_edit, finish_and_grip, False


# ---- rehearsal of the saving, without MuJoCo -------------------------------------------------------------------------------------------------------------
def real_observation():
    """What two_arm.py line 833 puts into the turn's result: made by the PR2 program's own ``observe`` from slightly crooked pieces."""
    if str(CODE / "src") not in sys.path:
        sys.path.insert(0, str(CODE / "src"))
    from rubiknetic.cube_logic.geometric import GeometricCube
    from rubiknetic.cube_logic.observe import observe
    c = GeometricCube()
    a = np.radians(0.7)
    small = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return observe(c.positions + 0.003, np.einsum("ij,njk->nik", small, c.rotations.astype(float)))


class Trace:
    """As handoff.py's TraceBlocks: only ``__array__``."""

    def __init__(self, a):
        self.a = a

    def __array__(self, dtype=None, copy=None):
        return self.a if dtype is None else self.a.astype(dtype)


def stand_in(X, key: str, move: dict, t0: float, t1: float):
    """(R, st, the rest of ``finish``'s arguments) as at the end of a real copy, with real object types and made-up numbers."""
    n, ang = 400, np.radians(1.0)
    t = np.linspace(t0 - 2.2, t1, n)
    ph = (t > t0).astype(int)
    turn = np.array([[np.cos(ang), -np.sin(ang), 0], [np.sin(ang), np.cos(ang), 0], [0, 0, 1]])
    cols = {"t": t[:, None], "phase": ph[:, None], "baseA_R": np.tile(np.eye(3).ravel(), (n, 1)), "core_R": np.array([(turn if p else np.eye(3)).ravel() for p in ph]), "core_rotvec_A": np.zeros((n, 3)),
            "layer_yawA_deg": np.zeros((n, 3)), "ctrlB": np.zeros((n, 7)), "apA_mm": np.full((n, 1), 55.7)}
    at, slices = 0, {}
    for k, v in cols.items():
        slices[k], at = [at, at + v.shape[1]], at + v.shape[1]
    trace = np.zeros((n, 28))
    trace[:, 0], trace[:, 3:5] = t, 19.9
    h = SimpleNamespace(trace=Trace(trace), d=SimpleNamespace(time=np.float64(t1)), mon=SimpleNamespace())
    sim = SimpleNamespace(violations=[X.DISCLOSURE.format(v="x")], numerical_failures=[])
    aud = SimpleNamespace(h=h, arm=SimpleNamespace(sim=sim), ready=True, rows=list(np.hstack(list(cols.values()))), col_slices=lambda: slices, phase_names=[X.FORK_PHASE, X.STOP_PHASE_END])
    same = {"trace_identical": True, "signals_identical": True, "first_mismatch": None}
    R = SimpleNamespace(AUD=aud, module_check=lambda: {"identical_to_pilot_commit": ["a.py"], "identical_after_crlf_to_lf": [], "differs": [], "not_in_pilot_commit": []}, peak_rss_mb=lambda: 900.0,
                        compare=lambda h, phases, tid: dict(same))
    move = {**move, "obs": real_observation(), "core_rot_deg": np.float64(1.0), "robot_stand_max": np.int64(0), "ok_causal": np.bool_(True), "jam_stop": {"t": np.float64(1.0), "by": "ft"}}
    X.State.variant_set, X.State.fork_t, X.State.prefix, X.State.forked = key, np.float64(t0 - 2.2), dict(same), True
    X.State.moves = [{"t_end": np.float64(t1), "move": move}]
    trial = {"tid": TURNS[key][0], "fault": None, "scored": False, "sequence": None}
    return R, SimpleNamespace(), (trial, {"artifacts_checked": 51, "artifacts_differ": [], "env_now": {"numpy": np.__version__}}, {"TwoArm.ctrl_step": "x"}, ["H0"], "end of phase", None, 1.0, np.float64(9.0))


def rehearse(X, key: str, where: Path) -> list[str]:
    """Saves one edited copy and the unchanged turn through the real ``finish`` and reads them back, in a folder that is removed again. [] or what fails."""
    rec = json.loads((X.PR2_RESULTS / "PR2" / f"{TURNS[key][0]}.json").read_bytes())
    X.set_target(key)
    pe, move = rec["phase_end_core_pose"], rec["turn_logs"][TURNS[key][1]]["move"]
    keep = {k: getattr(X.State, k) for k in ("role", "variant_set", "forked", "fork_t", "prefix", "edit", "moves")}
    X.rehearsing = True
    try:
        R, st, rest = stand_in(X, key, move, pe[X.FORK_PHASE]["t"], pe[X.STOP_PHASE_END]["t"])
        out = []
        for role in (TURNS[key][3][0], "control"):
            X.State.role = role
            X.State.edit = None if role == "control" else {"variant": role, "t": np.float64(1.0), "qpos_after": [0.0] * 7, "max_cubie_robot_penetration_after_mm": np.float64(0.4)}
            R.AUD.arm.sim.violations = [] if role == "control" else [X.DISCLOSURE.format(v=role)]
            (where / role).mkdir(parents=True, exist_ok=True)
            rc = X.finish(R, st, where, *rest)
            out += [f"{role}: {m}" for m in missing(where / role, X)] + ([] if rc in (0, 1) else [f"{role}: exit {rc}"])
        S = json.loads((where / "control" / "summary.json").read_text(encoding="utf-8"))
        if S["moves_after_fork"][0]["move"]["obs"].get("type") != "Observation":
            out.append("the observation was not saved")
        if not read_turn(X, key, where, {"deg": 1.0, "t": pe[X.FORK_PHASE]["t"]}).get("turn"):
            out.append("the turn cannot be read")
        return out
    except Exception as e:  # noqa: BLE001
        return [f"{type(e).__name__}: {e}"[:200]]
    finally:
        X.rehearsing = False
        for k, v in keep.items():
            setattr(X.State, k, v)
        shutil.rmtree(where, ignore_errors=True)


# ---- dry: every input, without MuJoCo -----------------------------------------------------------------------------------------------------------------
def dry(keys) -> int:
    sys.modules["mujoco"] = None
    X = load_x()
    bad = []
    records, manifest = X.PR2_RESULTS / "PR2", X.PR2_RESULTS / "MANIFEST.json"
    man = json.loads(manifest.read_bytes())
    head = (CODE / ".git").read_text().split("gitdir: ")[1].strip().replace("C:/", "/mnt/c/")
    if Path(head, "HEAD").read_text().strip() != X.PR2_COMMIT:
        bad.append("the code checkout is not at the PR2 commit")
    if blob(CODE / "experiments/D41_rca_replay/replay.py") != REPLAY_BLOB:
        bad.append("D41 replay.py differs")
    n = 0
    for line in (X.HERE / "py_blobs_2276c24.tsv").read_text().splitlines():
        sha, path = line.split("\t", 1)
        n += 1
        if not (CODE / path).is_file() or blob(CODE / path) != sha:
            bad.append(f"code differs from the PR2 commit: {path}")
    differ = [a for a, h in man["artifacts"].items() if not (CODE / a).is_file() or hashlib.sha256((CODE / a).read_bytes()).hexdigest() != h]
    bad += [f"input differs from PR2's manifest: {a}" for a in differ]
    import scipy
    now = {"numpy": np.__version__, "scipy": scipy.__version__, "python": ".".join(map(str, sys.version_info[:3]))}
    try:
        from importlib.metadata import version
        now["mujoco"] = version("mujoco")                           # the installed version, without importing it
    except Exception as e:  # noqa: BLE001
        bad.append(f"mujoco version unknown: {e}")
    bad += [f"{k} is {v}, PR2 had {man['environment'].get(k)}" for k, v in now.items() if str(man["environment"].get(k)) != v]
    print(f"code files compared: {n}; inputs compared with the manifest: {len(man['artifacts'])}; versions {now}")
    trials = {t["tid"]: t for t in json.loads((CODE / "experiments/E9_scored_g4/pilot_r2/trials.json").read_bytes())["trials"]}
    for key in keys:
        tid, turn, folder, variants = TURNS[key]
        X.set_target(key)
        bad += X.preflight(CODE, records, manifest, X.HERE / "out" / folder)
        rec = json.loads((records / f"{tid}.json").read_bytes())
        pe, log = rec["phase_end_core_pose"], rec["turn_logs"][turn]
        names = list(pe)
        t0, t1 = pe[names[names.index(X.FORK_PHASE) - 1]]["t"], pe[X.STOP_PHASE_END]["t"]
        if hashlib.sha256((CODE / trials[tid]["plan"]).read_bytes()).hexdigest() != rec["plan_sha256"]:
            bad.append(f"{tid}: plan differs from the record's")
        for f in (".trace.npz", ".signals.npz"):
            if not (records / f"{tid}{f}").is_file():
                bad.append(f"{tid}{f} missing")
        done = (X.HERE / "out" / folder / "control" / "summary.json").is_file()
        print(f"{key}: {tid} {turn} {log['face']} {log.get('side', '+x')} {rec['hold']}, record {log['move']['core_rot_deg']:.6f} deg, copies made at {t0:.1f} s, end {t1:.1f} s, copies {variants}, output there: {done}")
        if key != "x4" and not bad:
            bad += [f"{key}: saving fails: {x}" for x in rehearse(X, key, X.HERE / "out" / f".rehearsal_{os.getpid()}")]
    free = shutil.disk_usage(X.HERE).free / 1e9
    if free < 2:
        bad.append(f"only {free:.1f} GB free for the outputs")
    print(f"saving rehearsed with the PR2 program's own object types: {not any('saving' in b for b in bad)}; {free:.0f} GB free")
    print("DRY RUN: " + ("all inputs ready" if not bad else "NOT READY:\n  " + "\n  ".join(bad)))
    return 1 if bad else 0


# ---- analyse ---------------------------------------------------------------------------------------------------------------------------------------------
def grip(folder: Path, before_turn_t: float) -> float | None:
    """Mean force of both pads of arm A together over the last 0.2 s before arm B's part begins."""
    if not (folder / "grip.npz").is_file():
        return None
    with np.load(folder / "grip.npz") as z:
        a = z["t_padforces_N"]
    a = a[(a[:, 0] > before_turn_t - 0.2) & (a[:, 0] <= before_turn_t)]
    return float(a[:, 1:].sum(1).mean()) if len(a) else None


def place(folder: Path, before_turn_t: float) -> np.ndarray | None:
    """Where the cube's centre sits in arm A's grip (mm) at the last stored moment before the turn."""
    with np.load(folder / "grip.npz") as z:
        a = z["t_place_in_A_mm"]
    a = a[a[:, 0] <= before_turn_t]
    return a[-1, 1:] if len(a) else None


def creep(folder: Path, X) -> float:
    """How far (degrees) the cube still turned in arm A's grip during the last 0.5 s before the turn."""
    with np.load(folder / "rows.npz") as z:
        names = [str(n) for n in z["phase_names"]]
        i = np.flatnonzero(z["phase"][:, 0].astype(int) == names.index(X.FORK_PHASE))
        t, A, cube = z["t"][i, 0], z["baseA_R"][i], z["core_R"][i]
    j = int(np.searchsorted(t, t[-1] - 0.5))
    a, b = (A[k].reshape(3, 3).T @ cube[k].reshape(3, 3) for k in (j, -1))
    return float(np.degrees(np.linalg.norm(X.rotvec(b @ a.T))))


def read_turn(X, key: str, folder: Path | None = None, record: dict | None = None) -> dict:
    """One turn: ``counts`` with its fit, or the reason why it does not count. A copy that fails is left out and named; the turn counts with the straight copy and two others."""
    tid, turn, name, copies = TURNS[key]
    X.set_target(key)
    folder = folder or X.HERE / "out" / name
    out = {"turn": f"{tid} {turn}", "counts": False}
    if not (folder / "control" / "summary.json").is_file():
        return {**out, "why": "not run"}
    if record is None:
        rec = json.loads((X.PR2_RESULTS / "PR2" / f"{tid}.json").read_bytes())
        record = {"deg": rec["turn_logs"][turn]["move"]["core_rot_deg"], "t": rec["phase_end_core_pose"][X.FORK_PHASE]["t"]}
    control, S = X.role_metrics(folder / "control")
    if not repeated(S) or control["exception"] or control.get("core_rot_deg") is None or abs(control["core_rot_deg"] - record["deg"]) > X.V1C_TOL_DEG:
        return {**out, "why": "the unchanged turn did not repeat the record"}
    crooked, still = np.array(control["r0_TA_end_deg"]), creep(folder / "control", X)
    out.update(record_deg=record["deg"], twist={"control": control["turn_rotvec_A_deg"]}, left_out={}, pad_force_N={"control": grip(folder / "control", record["t"])}, shifted_mm={}, creep_deg={"control": still})
    for v in copies:
        why = None
        if not (folder / v / "summary.json").is_file():
            out["left_out"][v] = "crashed"
            continue
        r = X.role_metrics(folder / v)[0]
        if r["exception"] or not r.get("Vm_ok") or r["violations_other_than_disclosed_edit"]:
            out["left_out"][v] = "broken"
            continue
        f, c = grip(folder / v, record["t"]), creep(folder / v, X)
        out["pad_force_N"][v], out["creep_deg"][v], out["twist"][v] = f, c, r["turn_rotvec_A_deg"]
        home, now = place(folder / "control", record["t"]), place(folder / v, record["t"])
        out["shifted_mm"][v] = None if home is None or now is None else float(np.linalg.norm(now - home))       # reported only: no limit was set
        aim = {"zero": 1.0, "x6_px": 1.0}.get(v, 1 - FACTOR.get(v, 1.0)) * crooked
        if f is None or f < LOST_N:
            why = "arm A lost its grip"
        elif (r["edit"] or {}).get("max_cubie_robot_penetration_after_mm", 0.0 if v == "x6_px" else np.inf) > X_PRESS:
            why = "the edit pressed the cube too far into the pads"
        elif np.linalg.norm(np.array(r["r0_TA_end_deg"]) - aim) > AIM:
            why = "the cube did not stay as crooked as it was set"
        elif c > still + SETTLED:
            why = "the cube was still moving when the turn began"
        if why:
            out["left_out"][v] = why
    if "zero" in copies and "zero" in out["left_out"]:
        out["note"] = "the check for program errors (zero copy) is missing"
    if "zero" in copies and "zero" not in out["left_out"] and np.linalg.norm(np.subtract(out["twist"]["zero"], out["twist"]["control"])) > ZERO:
        return {**out, "why": "the edit with angle zero changes the twist: program error"}
    good = {v: out["twist"][v] for v in COPIES if v not in out["left_out"]}
    if "c5_sq" not in good or len(good) < 3:
        return {**out, "why": "the straight copy and two others are needed"}
    from straight_cube_rule import fit
    return {**out, "counts": True, "fit": fit(out["twist"]["control"], good)}


def repeated(S: dict) -> bool:
    pre, bits = S.get("prefix_bit_identity") or {}, S.get("bit_identity") or {}
    return bool(pre.get("trace_identical") and pre.get("signals_identical") and bits.get("trace_identical") and bits.get("signals_identical") and not (S.get("modules") or {}).get("differs"))


def reading(rows: dict) -> dict:
    """The reading comes from the half turns only; the quarter turn stands beside it and changes nothing."""
    from straight_cube_rule import together
    q = {"quarter_turn_beside": together([rows[QUARTER]["fit"]]) if rows[QUARTER]["counts"] else rows[QUARTER]["why"]}
    waiting = [k for k in HALF if rows[k].get("why") == "not run"]
    if waiting:
        return {"reading": "none yet: not all half turns have run", "waiting": waiting, **q}
    error = [k for k in (*HALF, QUARTER) if "program error" in rows[k].get("why", "")]
    if error:
        return {"reading": "none: program error", "turns": error, **q}
    good = [rows[k]["fit"] for k in HALF if rows[k]["counts"]]
    if len(good) < ENOUGH:
        return {"reading": f"none: only {len(good)} half turns count", **q}
    notes = [f"{k}: {rows[k]['note']}" for k in HALF if rows[k].get("note")]
    return {**together(good), **({"notes": notes} if notes else {}), **q}


def analyse() -> int:
    sys.modules["mujoco"] = None
    X = load_x()
    rows = {k: read_turn(X, k) for k in (*HALF, QUARTER)}
    print(json.dumps({"DIAGNOSTIC_STATE_EDIT": True, "turns": rows, "half_turns_together": reading(rows)}, indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)))
    return 0


def aside(folder: Path) -> Path | None:
    """What an earlier, unfinished try has left is renamed, not opened and not deleted."""
    if not folder.exists():
        return None
    new = folder.with_name(folder.name + "__interrupted_" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    folder.rename(new)
    return new


def outcome(rc: int, folder: Path) -> int:
    """7: a copy or the unchanged turn could not be saved. 0: done. 1: the unchanged turn failed. 4: the unchanged turn is good, but a copy was killed from outside (a signal, e.g. no memory): worth one more try.
    A copy that crashed by itself would crash again, because the simulator repeats itself; the job is done and the reading leaves that copy out."""
    f = folder / "control" / "summary.json"
    if rc in (0, NOT_SAVED) or not f.is_file():
        return rc
    S = json.loads(f.read_text())
    if not repeated(S) or S["exception"]:
        return 1
    return 4 if any(c < 0 for c in (S.get("children_exit") or {}).values()) else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("dry", "run", "check", "analyse"))
    ap.add_argument("--turn", choices=sorted(TURNS))
    a = ap.parse_args()
    if a.what == "dry":
        return dry([a.turn] if a.turn else list(TURNS))
    if a.what == "analyse":
        return analyse()
    if a.turn is None:
        ap.error(f"{a.what} needs --turn")
    if a.what == "check":
        sys.modules["mujoco"] = None
        lack = complete(load_x(), a.turn)
        print(f"{a.turn}: " + ("files complete and readable (no value is printed)" if not lack else "NOT COMPLETE: " + "; ".join(lack)))
        return 1 if lack else 0
    X = load_x()
    folder = X.HERE / "out" / TURNS[a.turn][2]
    old = aside(folder)                                               # only this test's own output of an earlier, unfinished try
    if old:
        print(f"moved aside unread: {old.name}", flush=True)
    rc = X.run(argparse.Namespace(variant=a.turn, code=str(CODE), records=str(X.PR2_RESULTS / "PR2"), manifest=str(X.PR2_RESULTS / "MANIFEST.json"), out=str(X.HERE / "out"),
                                    min_free_gb=5.0))
    return outcome(rc, folder)


if __name__ == "__main__":
    sys.exit(main())
