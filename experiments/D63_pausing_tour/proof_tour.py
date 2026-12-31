"""D63: the one real proof tour (RUN_CARD_PROOF_TOUR.md): a stored G4 tour again, with a pause before EVERY operation but one kind, compared bit for bit (PROPOSAL; UNSCORED; NEVER RUN; 2026-12-24,
fitted to the robot that aims on 2026-12-31). The one kind: a half turn directly after a receive of arm A. That receive is aimed for the half turn, so both come out of the same pause.

  python -B proof_tour.py --record S28176.json --plan SEQ.json                                                looks at files, machine and other runs. No MuJoCo, no tour (default)
  python -B proof_tour.py --record ... --plan ... --approval P-NNN --out NEW_DIR --start-test                 two to three minutes; ends by itself
  python -B proof_tour.py --record ... --plan ... --approval P-NNN --out NEW_DIR --after START_DIR --go       the tour, about 2.3 hours

The last two are refused as long as ``pausing_source.ENABLED`` is False, without the user's row in the main tree's decision log, without the files of round 4 that are not in git, with other libraries
than in round 4, with less than 5000 MB available, and while another run of THIS project is active; other projects are named and ignored. A lock keeps a second start away, from any checkout.

At each pause the operation that stands in the stored plan is given back. Nothing else is done there, so this shows that the program with pauses is the program without them; that the real work of a pause
(pictures, reader, compiler, in their own processes) touches nothing either is a second tour.
Whatever ends the tour early (disturbed, an error, Ctrl-C, a normal kill): what had happened so far is written into the folder first. After each pause a line goes into progress.jsonl.
Ends with 0: identical, or the start test passed; 1: not identical, or not finished; 2: refused; 3: ended early, see broken.json.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import platform
import re
import signal
import sys
import threading
import time
import traceback
from pathlib import Path

if __name__ == "__main__" and not {"--go", "--start-test"} & set(sys.argv):
    sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pause as P  # noqa: E402
import pausing_source as S  # noqa: E402
import same_tour as ST  # noqa: E402

# mjSTATE_INTEGRATION and the derived arrays that controllers read. ASSUMPTION: written without MuJoCo at hand; a name that does not exist stops the tour at the first pause, before the first operation
DATA = ("time", "qpos", "qvel", "act", "qacc_warmstart", "ctrl", "qfrc_applied", "xfrc_applied", "eq_active", "mocap_pos", "mocap_quat", "userdata", "plugin_state",
        "xpos", "xquat", "xmat", "xipos", "site_xpos", "site_xmat", "sensordata", "actuator_force", "actuator_length", "qfrc_passive", "qfrc_bias", "qacc", "cvel", "ncon")


DECISIONS = Path("/mnt/c/dev/Rubiknetic/docs/DECISION_LOG.md")          # the main tree, only read
LOCK = Path("/tmp/rubiknetic_d63_proof_tour.lock")                     # one for all checkouts
PROC = Path("/proc")
MIN_MB = 5000
START_TEST_LIMIT_S = 600                                               # it ends by itself long before


# ---- before a start -------------------------------------------------------------------------------------------------------------------------------------
def version() -> str:
    return S.program(S.pausing(S.original()))["sha256"][:12]


def approved(number: str | None, trial: str) -> list[str]:
    """Exactly one row of that number in the main tree's decision log, naming this run, this tour and this version, with the user's own yes in the last cell and nothing left open."""
    if not re.fullmatch(r"P-[0-9]+", number or ""):
        return ["--approval P-NNN is missing: the row with the user's yes"]
    try:
        rows = [r for r in DECISIONS.read_text(encoding="utf-8").replace("\r", "").split("\n") if r.startswith(f"| {number} |")]
    except OSError as e:
        return [f"{DECISIONS}: {type(e).__name__}"]
    if len(rows) != 1:
        return [f"{DECISIONS} does not have exactly one row {number}"]
    r = rows[0]
    p = [f"{number} does not name {w!r}" for w in ("proof tour of the pausing version", f"stored tour {trial} ", f"version `{version()}`") if w not in r]
    if not re.search(r"\| \*\*APPROVED \(USER DECISION 20[0-9]{2}-[0-9]{2}-[0-9]{2}\)\*\* \|[ \t]*$", r):
        p.append(f"the status of {number} is not **APPROVED (USER DECISION yyyy-mm-dd)**")
    if re.search(r"not approved|<[^>]*>", r, re.I):
        p.append(f"{number} says \"not approved\" or still has an unfilled <...>")
    return p


RUN_NAMES = re.compile(r"(^|[ /])(run|seq_tour|replay[a-z0-9_]*|x_t18_variants|straight_cube_tests|make_tour_gif|calib[a-z_]*|proof_tour|compile_batch|compile_ends|g6_compile)\.py|"
                       r"(run_pilot|after_pilot_queue|run_candidate|run_stage0|run_smoke|run_straight_cube_tests|s1_compile)\.sh")


def other_runs() -> tuple[list[str], list[str]]:
    """(runs of this project, runs of other projects), as run_straight_cube_tests.sh of D62 looks for them: MuJoCo loaded, or a name that is about to load it. This process, its parents and its
    children do not count, nor do unit tests and reports without MuJoCo."""
    def parent(p: int) -> int:
        try:
            return int(re.search(r"^PPid:\s*([0-9]+)", (PROC / str(p) / "status").read_text(), re.M).group(1))
        except (OSError, AttributeError):
            return 0
    above, p = {os.getpid()}, os.getpid()
    while p > 1:
        p = parent(p)
        above.add(p)
    ours, others = [], []
    for d in sorted(PROC.glob("[0-9]*")):
        pid = int(d.name)
        try:
            words = [w.decode("utf-8", "replace") for w in (d / "cmdline").read_bytes().split(b"\0")]
        except OSError:
            continue
        c = " ".join(words).strip()
        if not c or pid in above or parent(pid) == os.getpid() or not (re.search("python", c) or re.search(r"\.sh\b", c)):
            continue
        try:
            where = os.readlink(d / "cwd")
        except OSError:
            where = ""
        try:
            loaded = "libmujoco" in (d / "maps").read_text()
        except OSError:
            loaded = False
        line = f"{pid} {where} {c[:110]}"
        if "rubiknetic" in f"{c} {where}".lower():
            if loaded or RUN_NAMES.search(c):
                ours.append(line)
        elif loaded:
            others.append(line)
    return ours, others


def available_mb() -> int:
    return int(re.search(r"^MemAvailable:\s*([0-9]+)", (PROC / "meminfo").read_text(), re.M).group(1)) // 1024


def environment() -> dict:
    """As the manifest of a round writes it, without loading MuJoCo."""
    from importlib.metadata import PackageNotFoundError
    from importlib.metadata import version as installed

    def of(name):
        try:
            return installed(name)
        except PackageNotFoundError:
            return "missing"
    cpu = re.search(r"^model name\s*:\s*(.*)$", Path("/proc/cpuinfo").read_text(), re.M)
    return {**{n: of(n) for n in ("mujoco", "numpy", "scipy")}, "python": platform.python_version(), "cpu": cpu.group(1).strip() if cpu else "unknown",
            "threads": {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}}


OUTSIDE_GIT = ("third_party_cad/", "experiments/D8_alignment/")        # robot model, gripper calibration, meshes; the magnets' table and its check records


def files_problems(record: Path) -> list[str]:
    """The files that the simulation reads and git does not hold, and the libraries, against the manifest of the round the stored tour comes from."""
    try:
        m = json.loads((record.parent.parent / "MANIFEST.json").read_bytes())
    except (OSError, ValueError):
        return ["the manifest of the stored tour's round is not there: robot model and magnets' table cannot be compared"]
    want, missing, other = {f: s for f, s in m["artifacts"].items() if f.startswith(OUTSIDE_GIT)}, [], []
    for f, sha in want.items():
        p = S.REPO / f
        if not p.is_file():
            missing.append(f)
        elif hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            other.append(f)
    out = [f"{len(x)} of {len(want)} files of the model and the magnets {what}: {', '.join(x[:3])}{' ...' if len(x) > 3 else ''}" for what, x in (("are missing", missing), ("are not those of that round", other)) if x]
    if not any(f.startswith("third_party_cad/") for f in want) or not any("/tables/" in f for f in want):
        out.append("the manifest does not name the robot model or the magnets' table")
    now = environment()
    return out + [f"{k} is {now.get(k)!r}, in that round it was {m['environment'].get(k)!r}" for k in m["environment_compared"] if now.get(k) != m["environment"].get(k)]


def machine_problems() -> list[str]:
    ours, others = other_runs()
    for x in others:
        print("other project, ignored:", x)
    mb = available_mb()
    return [f"another run of this project is active: {x}" for x in ours] + ([] if mb >= MIN_MB else [f"only {mb} MB available, {MIN_MB} needed"])


def start_test_problems(folder: Path | None, record: Path) -> list[str]:
    try:
        t = json.loads((folder / "start_test.json").read_bytes())
    except (OSError, ValueError, TypeError, AttributeError):
        return ["--after: the folder of a start test that passed"]
    same = t.get("passed") is True and t.get("version") == version() and t.get("pause_py") == S.program("")["pause_py_sha256"] and t.get("record_sha256") == hashlib.sha256(record.read_bytes()).hexdigest()
    return [] if same else ["--after: that start test did not pass, or was made with another program or another tour"]


def before_start(a, rec: dict) -> list[str]:
    return approved(a.approval, rec["trial_id"]) + files_problems(a.record) + machine_problems() + ([] if a.start_test else start_test_problems(a.after, a.record))


def lock():
    """The open lock file, or None: somebody else holds it. The kernel lets it go when this process ends, however it ends."""
    f = open(LOCK, "a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f


# ---- the tour ---------------------------------------------------------------------------------------------------------------------------------------------
def state_of(arm, h) -> dict:
    d = arm.d
    c = {f"data.contact.{k}": np.array(getattr(d.contact, k)) for k in ("geom1", "geom2", "dist", "pos", "frame")}
    return {**P.physics_state(d, DATA), **c, **P.controller_state(arm, h)}


class ProofPause(P.Pause):
    """Gives the stored operations one by one, each followed by the next pause; an aimed receive together with its half turn. Bare operations and a pause while arm B holds the cube are accepted HERE ONLY; each pause says so in the record."""

    def __init__(self, ops: list, state_of, globals_of, seconds: float = 60, out: Path | None = None):
        super().__init__(self._next, state_of, globals_of, seconds=seconds, toy_plans=True)
        self.left, self.out, self.rec, self.h, self.rows, self.not_read = list(ops), out, None, None, [], {}

    def _all(self, arm, h) -> dict:
        state = self.state_of(arm, h)
        P.walk(dict(self.globals_of()), "global", state)
        self.not_read = P.unread(state)                      # as Pause._all, and what could not be opened is kept for the start test
        return P.digest(state)

    def _next(self, _moment) -> list:
        if not self.left:
            return []                                        # the last pause: nothing follows
        ops = [self.left.pop(0)]
        if ops[0]["op"] == "a_receive" and self.left and self.left[0]["op"] == "turn" and self.left[0]["move"].endswith("2"):
            ops.append(self.left.pop(0))
        return [*ops, {**P.pause_op(np.zeros(7)), "nomA": ops[-1]["nomA"]}]

    def resume(self, ops, i, rec, arm, h, check=lambda whole, fault: None, kinds=None):
        self._loose, self.rec, self.h = True, rec, h         # kept for the case that the tour ends early
        got = super().resume(ops, i, rec, arm, h, check, kinds)
        e = self.log[-1]
        e["proof"] = True
        e.pop("plan", None)                                  # one operation or two of the stored plan; its hash stays
        self.rows.append(int(np.asarray(h.trace).shape[0]))
        if self.out is not None:
            with open(self.out / "progress.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"pause": len(self.log), **{k: e[k] for k in ("op", "outcome", "sim_time_before", "wall_s")}, "clock": time.strftime("%FT%TZ", time.gmtime())}) + "\n")
                f.flush()
                os.fsync(f.fileno())
        return got


class StartTestPause(ProofPause):
    """The start test: two pauses one after the other before the first operation, then no plan. The tour then ends by itself in a safe stop. Everything that a pause looks at has been looked at three
    times by then, on the real objects."""

    def _next(self, _moment):
        return [{**P.pause_op(np.zeros(7)), "nomA": self.left[0]["nomA"]}] if len(self.log) == 1 else None


def write_broken(out: Path, e: BaseException, pause=None, phases=()) -> None:
    """What had happened until the tour ended early. Every part by itself: one that cannot be written does not take the others with it."""
    rec = getattr(e, "record", None) or getattr(pause, "rec", None)
    h = getattr(pause, "h", None)

    def text(name, x):
        (out / name).write_text(json.dumps(x, indent=1, default=lambda v: v.tolist() if isinstance(v, np.ndarray) else float(v) if isinstance(v, np.generic) else repr(v)), encoding="utf-8")
    parts = {"broken.json": lambda: text("broken.json", {"error": f"{type(e).__name__}: {e}", "where": traceback.format_exception(e), "disturbed_during_a_pause": isinstance(e, P.NotStill),
                                                         "pauses_finished": len(getattr(pause, "rows", [])), "record_kept": rec is not None, "no_result": True}),
             "record_so_far.json": lambda: rec is not None and text("record_so_far.json", {k: v for k, v in rec.items() if not k.startswith("_")}),
             "trace_so_far.npz": lambda: h is not None and np.savez_compressed(out / "trace_so_far.npz", tr=np.array(h.trace), phases=np.array(list(phases))),
             "signals_so_far.npz": lambda: h is not None and np.savez_compressed(out / "signals_so_far.npz", **h.mon.export())}
    for name, write in parts.items():
        try:
            write()
        except Exception as x:  # noqa: BLE001
            print(f"{name} could not be written: {type(x).__name__}: {x}", file=sys.stderr)


def stored(record: Path, plan: Path) -> tuple[dict, dict, dict]:
    """(record, arrays, plan) of the old tour, or ValueError with what is wrong."""
    rec, raw = json.loads(record.read_bytes()), plan.read_bytes()
    p, arrays = json.loads(raw), {}
    for name, f in rec["array_files"].items():
        b = (record.parent / f["file"]).read_bytes()
        if hashlib.sha256(b).hexdigest() != f["sha256"]:
            raise ValueError(f"{f['file']} is not the file of the record")
        with np.load(record.parent / f["file"]) as z:
            arrays[name] = {k: z[k] for k in z.files}
    problems = {"another plan": hashlib.sha256(raw).hexdigest() != rec["plan_sha256"], "not a finished c1 tour without fault or retry": rec["hold"] != "c1" or rec["safe_stop"] is not None
                or rec["fault"] is not None or rec["void"] or rec["ops_completed"] != len(p["ops"]), "it begins with a carry (two audit numbers would differ, DESIGN.md section 2)": p["ops"][0]["op"] == "carry"}
    if any(problems.values()):
        raise ValueError("; ".join(k for k, v in problems.items() if v))
    return rec, arrays, p


def together(ops: list) -> int:
    """How many half turns come together with the receive before them."""
    return sum(a["op"] == "a_receive" and b["op"] == "turn" and b["move"].endswith("2") for a, b in zip(ops, ops[1:]))


def tour(rec: dict, plan: dict, out: Path, kind=ProofPause) -> tuple[dict, dict, ProofPause]:
    """The new tour. Needs MuJoCo."""
    sys.path.insert(0, str(HERE.parent / "D26_handoff_pilot"))
    import handoff as HO
    import mujoco
    mod = S.load(HO)
    pause = mod.PAUSE = kind(plan["ops"], state_of, lambda: {"callback": id(mujoco.get_mjcb_passive()), "K_P": HO.TA.K_P, "OPEN_MIDTURN": HO.TA.OPEN_MIDTURN, "phases": list(HO.PHASES)}, out=out)
    first = {**plan, "ops": [{**P.pause_op(np.zeros(7)), "nomA": plan["ops"][0]["nomA"]}]}
    f = out / "plan_with_a_pause.json"
    f.write_text(json.dumps(first), encoding="utf-8")
    try:
        new = mod.run(int(rec["seed"]), rec["hold"], str(f))
    except BaseException as e:                               # disturbed, an error, Ctrl-C, a normal kill: first what there is, then the error goes on
        write_broken(out, e, pause, HO.PHASES)
        e.written = True
        raise
    finally:
        HO.TR.MagnetSystem.uninstall()
    arrays = mod.split_arrays(new)
    mod.write_outputs(out, "proof", new, arrays)
    return new, arrays, pause


def start_test_result(old: dict, arrays: dict, new: dict, got: dict, pause) -> dict:
    """Did the start go as it should, and is the tour up to the first pause the stored one, bit for bit?"""
    rows, d = (pause.rows or [0])[0], []
    a, b = np.asarray(arrays["trace"]["tr"])[:rows], np.asarray(got["trace"]["tr"])[:rows]
    if rows == 0 or a.shape != b.shape or a.tobytes() != b.tobytes():
        d.append(f"trace, the first {rows} rows")
    mine = {k: v for k, v in got["signals"].items() if not k.startswith("SAFE_STOP|")}
    d += ST.differences({}, {"signals": {k: arrays["signals"][k] for k in mine if k in arrays["signals"]}}, {}, {"signals": mine})
    d += [x for x in ST.differences({k: old.get(k) for k in BEFORE}, {}, {k: new.get(k) for k in BEFORE}, {})]
    out = [e["outcome"] for e in new["pauses"]]
    stop = new.get("safe_stop") or {}
    went = out == [P.PLAN, P.NO_PLAN] and stop.get("reason") == P.REASON[P.NO_PLAN] and stop.get("state") == "KNOWN" and new.get("ops_completed") == 0
    return {"passed": went and not d, "went_as_planned": went, "pauses": out, "safe_stop": stop, "rows_compared": rows, "differences": d,
            "not_looked_at": sorted(set(pause.not_read))[:50]}


BEFORE = ("t0", "t0_observed_state", "t0_solved", "seed", "hold", "cinA_t0_minus_plan_nominal_mm")      # fields that stand before the first operation


def _stop(*_a):
    raise KeyboardInterrupt("ended from outside")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", type=Path, required=True)
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--approval")
    ap.add_argument("--after", type=Path)
    how = ap.add_mutually_exclusive_group()
    how.add_argument("--go", action="store_true")
    how.add_argument("--start-test", action="store_true")
    a = ap.parse_args()
    try:
        rec, arrays, plan = stored(a.record, a.plan)
    except (OSError, KeyError, ValueError) as e:
        print("REFUSED:", e)
        return 2
    kinds = [o["op"] for o in plan["ops"]]
    print(json.dumps({"tour": rec["trial_id"], "hours_then": round(rec["wall_s"] / 3600, 2), "operations": len(kinds), "pauses": len(kinds) + 1 - together(plan["ops"]), "kinds": {k: kinds.count(k) for k in sorted(set(kinds))},
                      "sideways_turns": sum(o["op"] == "turn" and o["side"] != "+x" for o in plan["ops"]), "enabled": S.ENABLED, "version": version()}))
    if not (a.go or a.start_test):
        p = files_problems(a.record) + machine_problems() + ([] if S.ENABLED else ["switched off (pausing_source.ENABLED)"])
        print("\n".join([*(f"NOT READY: {x}" for x in p), "looked at; nothing was started"]))
        return 0
    if not S.ENABLED or a.out is None or a.out.exists():
        print("REFUSED: switched off (pausing_source.ENABLED)" if not S.ENABLED else "REFUSED: --out must be a new folder")
        return 2
    held = lock()
    p = ["it is running already (lock file)"] if held is None else before_start(a, rec)
    if p:
        print("\n".join(f"REFUSED: {x}" for x in p))
        return 2
    a.out.mkdir(parents=True)
    signal.signal(signal.SIGTERM, _stop)
    limit = threading.Timer(START_TEST_LIMIT_S, os.kill, (os.getpid(), signal.SIGTERM))
    limit.daemon = True
    if a.start_test:
        limit.start()
    try:
        new, got, pause = tour(rec, plan, a.out, *([StartTestPause] if a.start_test else []))
    except BaseException as e:  # noqa: BLE001  (KeyboardInterrupt too: nothing may end without a trace)
        if not getattr(e, "written", False):
            write_broken(a.out, e)
        traceback.print_exception(e)
        print("ENDED EARLY, no result:", f"{type(e).__name__}: {e}"[:300], "- see", a.out / "broken.json")
        return 3
    finally:
        limit.cancel()
    if a.start_test:
        r = {**start_test_result(rec, arrays, new, got, pause), "version": version(), "pause_py": S.program("")["pause_py_sha256"], "record_sha256": hashlib.sha256(a.record.read_bytes()).hexdigest()}
        (a.out / "start_test.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
        print("START TEST PASSED" if r["passed"] else "START TEST NOT PASSED", r["differences"][:10], r["pauses"], r["safe_stop"])
        return 0 if r["passed"] else 1
    d = ST.differences(rec, arrays, new, got)
    done = new.get("safe_stop") is None and new.get("ops_completed") == len(kinds)
    (a.out / "comparison.json").write_text(json.dumps({"identical": not d and done, "finished": done, "safe_stop": new.get("safe_stop"), "differences": d}, indent=1), encoding="utf-8")
    print("IDENTICAL" if not d and done else "NOT IDENTICAL", d[:10], new.get("safe_stop"))
    return 0 if not d and done else 1


if __name__ == "__main__":
    sys.exit(main())
