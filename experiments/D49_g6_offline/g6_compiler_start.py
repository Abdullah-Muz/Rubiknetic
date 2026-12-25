"""The compiler's program for its guarded process: the list of its files with hashes, and the short real start (UNSCORED; PROPOSAL; NOT CONNECTED; G6_COMPILER_GUARD_2026-12-24.md, section 6).

  python -B g6_compiler_start.py --model CHECKOUT                  compares every file with the list; MuJoCo is not loaded, nothing is started
  python -B g6_compiler_start.py --model CHECKOUT --rehearse       the same, then the way of the start in the guard with stand-ins for MuJoCo and the planner (g6_compiler_rehearsal.py)
  python -B g6_compiler_start.py --model CHECKOUT --start          THE SHORT REAL START: loads the compiler in the guard, asks one question, ends. No plan, no step, no picture. One try for each command
  python -B g6_compiler_start.py --model CHECKOUT --write-list F   one ordinary load OUTSIDE the guard: which programs and library modules, which files Python opens, time, memory. Same limits

CHECKOUT holds ``third_party_cad`` (robot model and meshes, which git does not follow); it is only read.
Private files stand in the list under a neutral name with their hash. Where they lie is read in the robot model's own text, in CHECKOUT; the hashes must be those of the list.

A start first does what ``--rehearse`` does, and does not begin if a file is missing. Until 2026-12-25 it did not, and the first try was lost to one (P-250).

Stop rule of a start: over after 300 s or 1,500 MB, or at the first forbidden call, whose number is named. It is never repeated by itself.
Exit code: 0 loaded, same numbers as outside; 21 did not load; 22 refused before anything began; 23 loaded, but other numbers (how much is said).
The result is printed and written to a new file, ``results/g6_compiler_start_<time>.json`` or ``--result FILE``. Names of private files and paths of this machine are replaced in both: an error may name a mesh."""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import resource
import struct
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_compiler_reach as RE  # noqa: E402
import g6_guard as GU  # noqa: E402

REPO = HERE.parents[1]
LIST = HERE / "results/g6_compiler_files_2026-12-25.json"
LIMITS = GU.Limits(300, 1500)
LOAD_SECONDS, LOAD_MB, MIN_MB = 290, 3000, 5000
DATA = tuple(f"experiments/{f}.json" for f in ("D22_face_reach/results/reach", "D22_face_reach/results/graph", "D28_g4_planner/results/coverage_coax_L6"))      # what the loaded programs open (read in the source; a test compares)
LATE = tuple(f"src/rubiknetic/cube_solve/{f}.py" for f in ("__init__", "facelets", "solver"))      # wanted only when a planning result is read, so a load without a plan does not show them
MODEL = "third_party_cad/robot/generated/xarm7_g2_1305+"              # .xml with its meshes, and the gripper's calibration (D18 layout.py). Private: git does not follow them
PATHS = ("experiments/D49_g6_offline", "experiments/D28_g4_planner", "experiments/D22_face_reach", "src")
STANDIN, REHEARSAL, PLANNER = HERE / "g6_compiler_standin.py", HERE / "g6_compiler_rehearsal.py", "experiments/D28_g4_planner/planner.py"
GENERATOR, INSTEAD = "src/rubiknetic/cube_logic/scramble.py", HERE / "g6_guard_no_generator.py"
NOT_INSIDE = re.compile(r"(trials|MANIFEST|recolour|g6_draws|compiled/|_registry|seed_audit)")      # lists, plans and draws: never in the compiler's process
FOUND, NOT_LOADED, REFUSED, OTHER_NUMBERS = 0, 21, 22, 23


# ---- the program ---------------------------------------------------------------------------------------------------------------------------------------------------
def places(d: dict, model: Path) -> dict:
    """{name inside the guard: (file here, SHA-256)}; ``ValueError`` names what is missing or changed."""
    files, bad = {n: (str(INSTEAD if n == GENERATOR else REPO / n), h) for n, h in d["files"].items()}, []
    try:
        have = {f.relative_to(model).as_posix(): (str(f), GU.sha256(f)) for f in model_files(model)}      # at the places that the model's own text names. Not "the first file with this hash":
    except (OSError, ValueError) as e:                                                                     # some lie in two folders, and then the compiler would have looked in the other one
        have = {}
        bad.append(f"the robot model cannot be read ({type(e).__name__})")
    files |= have
    got = sorted(h for _, h in have.values())
    bad += [f"{x['name']} was not found by its hash" for x in d["private"] if x["sha256"] not in got]
    if not bad and got != sorted(x["sha256"] for x in d["private"]):
        bad.append("the robot model has other files than the list")
    for n, (f, h) in files.items():
        if not Path(f).is_file() or GU.sha256(Path(f)) != h:
            bad.append(f"{n} is missing or not the pinned file")
        if NOT_INSIDE.search(n):
            bad.append(f"{n} must not be inside")
    if bad:
        raise ValueError("; ".join(bad[:5]) + (f"; and {len(bad) - 5} more" if len(bad) > 5 else ""))
    return files


def program(d: dict, model: Path) -> GU.Program:
    site = Path(next(p for p in sys.path if p.endswith("site-packages")))
    return GU.Program("g6_compile_inside", places(d, model), tuple(d["program_path"]), tuple(str(site / p) for p in d["packages"]), tuple(d["preload"]), disk=True)


# ---- nothing may be missing -----------------------------------------------------------------------------------------------------------------------------------------------
def reach_problems(d: dict, walk=None) -> list[str]:
    """What the source reaches, by name or by path, and the list does not hold (``g6_compiler_reach``)."""
    r = RE.differences(set(d["files"]), walk or RE.Walk())
    return ([f"{f} is reached from {places[0][0]}, {places[0][1]}, and is not on the list" for f, places in sorted(r["missing"].items())]
            + [f"open question: {p}, {w}: {what} ({why})" for (p, w, what), why in sorted(r["open"].items())]
            + [f"an explanation that nobody needs any more: {x}" for x in r["unused"]] + [f"{f} is listed, but nothing reaches it" for f in r["not reached"] if f not in RE.NOT_NEEDED])


def rehearse(d: dict, files: dict) -> tuple[list[str], dict]:
    """(problems, what the rehearsal reports)"""
    import dataclasses
    own = {**files, PLANNER: (str(STANDIN), GU.sha256(STANDIN)), "standin/mujoco/__init__.py": (str(STANDIN), GU.sha256(STANDIN)), "standin/g6_compiler_rehearsal.py": (str(REHEARSAL), GU.sha256(REHEARSAL))}
    p = GU.Program("g6_compiler_rehearsal", own, (*d["program_path"], "standin"), GU.package_folders("numpy", "scipy"), tuple(d["preload"]), disk=True)
    try:
        r = GU.call("loaded", [], p, GU.Limits(120, 800)).reply
    except GU.GuardFailed as e:
        return [f"rehearsal: {e}"], {}
    want = {f for f in files if f.endswith(".py")} - set(RE.NOT_NEEDED)
    bad = [f"rehearsal: {f} was not loaded" for f in sorted(want - set(r["programs"]))]
    bad += [f"rehearsal: {what}" for what, ok in (("a table is empty", all(r["tables"])), ("no calibration", r["calibration"]), ("the robot model cannot be opened", r["model"]),
                                                  (f"{r['meshes_missing']} of {r['meshes']} meshes cannot be opened", r["meshes"] > 0 and not r["meshes_missing"])) if not ok]
    return bad, r


def clean(text: str, d: dict, files: dict, model: Path) -> str:
    """Without names of private files and of folders on this machine."""
    names, secret = {x["sha256"]: x["name"] for x in d["private"]}, {}
    for n, (_, h) in files.items():
        if h in names:
            secret |= {n: names[h], Path(n).name: names[h], Path(n).stem: names[h]}
    try:
        secret |= {m: "private_mesh" for m in re.findall(r'<mesh[^>]*\bname="([^"]+)"', (Path(model) / f"{MODEL}.xml").read_text(encoding="utf-8")) if m not in secret}
    except OSError:
        pass
    for s in sorted((s for s in secret if len(s) > 3), key=len, reverse=True):
        text = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(s)}(?![A-Za-z0-9_])", secret[s], text)
    text = re.sub(r"third_party_cad[^\s'\":,;)]*", "<private>", text)
    return re.sub(r"/(?:mnt|home|tmp|Users|root)/[^\s'\":,;)]*", "<path>", text)


def difference(a, b) -> float | None:
    """The largest difference of two answers with the same names; None if the names differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        d = [difference(a[k], b[k]) for k in a] if a.keys() == b.keys() else [None]
    elif isinstance(a, list) and isinstance(b, list):
        d = [difference(x, y) for x, y in zip(a, b)] if len(a) == len(b) else [None]
    elif all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b)):
        return abs(a - b)
    else:
        return 0.0 if a == b else None
    return None if None in d else max(d, default=0.0)


# ---- before anything is loaded ----------------------------------------------------------------------------------------------------------------------------------------
def busy() -> str | None:
    """Another simulation of this project, or too little memory."""
    mb = int(re.search(r"^MemAvailable:\s*([0-9]+)", Path("/proc/meminfo").read_text(), re.M).group(1)) // 1024
    if mb < MIN_MB:
        return f"only {mb} MB of memory available, {MIN_MB} are needed"
    for p in Path("/proc").glob("[0-9]*"):
        try:
            maps, cmd = (p / "maps").read_text(), (p / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if int(p.name) != os.getpid() and "libmujoco" in maps and re.search("rubiknetic", cmd + maps, re.I):
            return f"another simulation of this project runs (process {p.name})"
    return None


# ---- the list: one load outside ----------------------------------------------------------------------------------------------------------------------------------------
def same_model(mj, twin, one) -> bool:
    import numpy as np
    a, b = (np.empty(mj.mj_sizeModel(m), np.uint8) for m in (twin, one))
    mj.mj_saveModel(twin, None, a), mj.mj_saveModel(one, None, b)
    return a.size == b.size and a.tobytes() == b.tobytes()


def compare_threads(mj, built: list) -> None:
    """Every model is built twice, with threads and without, from an empty cache; the bytes are compared. The one without is handed on."""
    build = mj.MjSpec.compile

    def compile(self, *a, **k):  # noqa: A001
        r, t = {"usethread_was": int(self.compiler.usethread)}, time.perf_counter()
        try:
            twin = self.copy()
            twin.compiler.usethread = 1
            mj.mj_clearCache(mj.mj_getCache())
            with_threads = build(twin)
            r["seconds_with"] = round(time.perf_counter() - t, 3)
        except Exception as e:  # noqa: BLE001  (the comparison may fail, the load goes on)
            with_threads, r["comparison_failed"] = None, f"{type(e).__name__}: {e}"[:200]
        mj.mj_clearCache(mj.mj_getCache())
        self.compiler.usethread, t = 0, time.perf_counter()
        m = build(self, *a, **k)
        r.update(seconds_without=round(time.perf_counter() - t, 3), meshes=int(m.nmesh))
        if with_threads is not None:
            try:
                r["same_bytes"] = same_model(mj, with_threads, m)
            except Exception as e:  # noqa: BLE001
                r["comparison_failed"] = f"{type(e).__name__}: {e}"[:200]
        built.append(r)
        return m
    mj.MjSpec.compile = compile


def would_be_refused() -> tuple:
    """The events that the guard's own checks forbid, read from its file."""
    text = GU.CHILD.read_text(encoding="utf-8")
    return tuple(re.findall(r'"([^"]+)"', re.search(r"NEVER_EVENTS = \((.*?)\)\n", text, re.S).group(1)))


def model_files(model: Path) -> list[Path]:
    """The robot model as its own text names it: XML, calibration, every mesh."""
    xml = Path(model) / f"{MODEL}.xml"
    text = xml.read_text(encoding="utf-8")
    if re.search(r"<include|<texture[^>]*file=|<hfield[^>]*file=", text):
        raise ValueError("the robot model names files of a kind that is not known here")
    folder = (xml.parent / re.search(r'meshdir="([^"]+)"', text).group(1)).resolve()
    return [xml, xml.with_name(f"{Path(MODEL).name}_gripper_calibration.json"), *(folder / f for f in sorted(set(re.findall(r'<mesh[^>]*file="([^"]+)"', text))))]


def load_outside(model: Path) -> dict:
    """Loads compiler and robot model once, as ``g6_compile_inside.prepare`` does, asks its question, and writes down what Python opened, imported and called. **What MuJoCo's own C code opens is not seen
    here:** that is the robot model, and ``model_files`` reads it from the model's text."""
    never, events, stage, opened = would_be_refused(), {}, ["imports"], {"imports": set(), "models": set(), "question": set()}

    def hook(event, args):
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            f = os.path.abspath(os.fsdecode(args[0]))
            if f.startswith((f"{REPO}/", f"{model}/")) and not f.endswith((".py", ".pyc")):
                opened[stage[0]].add(f)
        if event.startswith(never):
            who, f = "", sys._getframe(1)
            while f and not who:
                n = f.f_code.co_filename
                who, f = f"{Path(n).name}:{f.f_lineno}" if "/experiments/" in n or "/src/rubiknetic/" in n else "", f.f_back
            if event != "open" and who and not who.startswith("g6_compiler_start"):
                events[f"{stage[0]}: {event} in {who}"] = str(args[0])[:60] if args else ""
    sys.addaudithook(hook)
    sys.path[:0] = [str(REPO / p) for p in PATHS] + [str(REPO / "experiments/P2_robot_model")]
    t0 = time.perf_counter()
    import g6_compile as G
    import build_model as bm                                                                          # the frozen program that names the model's folder; only this name is changed, in memory
    bm.OUT_DIR = Path(model) / Path(bm.OUT_DIR).relative_to(REPO)
    G._cb()
    import g6_compile_inside as I
    import mujoco as mj

    def no_step(*_a, **_k):
        raise RuntimeError("a load only: no step")
    mj.mj_step = mj.mj_step1 = mj.mj_step2 = no_step
    built, t1 = [], time.perf_counter()
    compare_threads(mj, built)
    stage[0] = "models"
    G.prepare_inside()
    t2, stage[0] = time.perf_counter(), "question"
    answer = I.ask_model()
    t3 = time.perf_counter()
    import importlib.metadata as md
    return {"mujoco": md.version("mujoco"), "seconds": {"imports": round(t1 - t0, 1), "models, each built twice": round(t2 - t1, 1), "question": round(t3 - t2, 2)},
            "peak_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), "models": built, "answer": answer, "events_the_guard_would_refuse": events,
            "opened_by_python": {k: sorted(v) for k, v in opened.items()}, "modules": {n: str(getattr(m, "__file__", None) or "") for n, m in sys.modules.items()},
            "threads_at_the_end": len(os.listdir("/proc/self/task"))}


def followed(names: list) -> set:
    """Those that git follows. Asked with git of Windows on a Windows disk."""
    exe, root = ("git.exe", subprocess.run(["wslpath", "-w", str(REPO)], capture_output=True, text=True, check=True).stdout.strip()) if str(REPO).startswith("/mnt/") else ("git", str(REPO))
    return set(subprocess.run([exe, "-c", "safe.directory=*", "-c", "core.quotepath=off", "-C", root, "ls-files", "--", *names], capture_output=True, text=True, check=True).stdout.split("\n"))


def imported(files: list) -> set:
    """Every module that these programs name in an import, anywhere."""
    import ast
    out = set()
    for f in files:
        for n in ast.walk(ast.parse(Path(f).read_text(encoding="utf-8"))):
            out |= {a.name for a in n.names} if isinstance(n, ast.Import) else {n.module, *(f"{n.module}.{a.name}" for a in n.names)} if isinstance(n, ast.ImportFrom) and n.module and not n.level else set()
    return out


def to_list(raw: dict, model: Path, git=followed) -> dict:
    """The list that is kept: programs (the modules that were loaded), tables, the model's files under neutral names, and the library modules that must be loaded beforehand."""
    model = Path(model).resolve()
    own = {Path(x).relative_to(REPO).as_posix() for x in raw["modules"].values() if x and Path(x).is_relative_to(REPO)} | set(DATA) | set(LATE)
    own |= {f for f in RE.differences(own, RE.Walk())["missing"]}                                    # programs that are loaded by path and never entered among the modules (P-250)
    own -= {f"{HERE.relative_to(REPO).as_posix()}/{n}" for n in (Path(__file__).name, "g6_guard.py")}
    hidden = own - git(sorted(own))
    if hidden:
        raise ValueError(f"{len(hidden)} loaded programs are not in git")
    named = imported([REPO / n for n in own if n.endswith(".py")])
    library = {n for n in named if n in raw["modules"] and n.partition(".")[0] in sys.stdlib_module_names}
    library |= {n for n in raw["modules"] if n.rpartition(".")[0] in library and n.partition(".")[0] in sys.stdlib_module_names}          # parts that load themselves later, as concurrent.futures.process
    library = sorted(library - set(GU.STANDARD) - {"sys", "os.path"})
    packages = sorted({n.partition(".")[0] for n in named if "/site-packages/" in raw["modules"].get(n, "")})
    private = sorted(GU.sha256(f) for f in model_files(model))
    size = {GU.sha256(f): f.stat().st_size >> 10 for f in model_files(model)}
    return {"what": "files of the compiler's guarded process (UNSCORED). Programs: the modules of one ordinary load outside the guard, no plan, no step. Tables: read in the source. Robot model: from its own text",
            "mujoco": raw["mujoco"], "files": {n: GU.sha256(INSTEAD if n == GENERATOR else REPO / n) for n in sorted(own)},
            "private": [{"name": f"private_{i:02d}", "sha256": h, "kb": size[h]} for i, h in enumerate(private, 1)], "program_path": list(PATHS),
            "packages": [p for n in packages for p in ((n, f"{n}.libs") if n in ("numpy", "scipy") else (n,))], "preload": library,
            "load_outside": {**{k: raw[k] for k in ("seconds", "peak_mb", "models", "answer")}, "events_the_guard_would_refuse": sorted(raw["events_the_guard_would_refuse"])}}      # without the paths


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--list", type=Path, default=LIST)
    ap.add_argument("--result", type=Path, help="with --start: where the result is written (a new file)")
    do = ap.add_mutually_exclusive_group()
    do.add_argument("--start", action="store_true")
    do.add_argument("--rehearse", action="store_true")
    do.add_argument("--write-list", type=Path, metavar="NEW_FILE")
    a = ap.parse_args(argv)
    why = busy() if a.start or a.write_list else None
    if why:
        print("REFUSED:", why)
        return REFUSED
    if a.write_list:
        import signal
        import threading
        signal.alarm(LOAD_SECONDS)

        def watch():
            while resource.getrusage(resource.RUSAGE_SELF).ru_maxrss < LOAD_MB << 10:
                time.sleep(0.2)
            os._exit(REFUSED)
        threading.Thread(target=watch, daemon=True).start()
        with open(a.write_list, "x", encoding="utf-8", newline="\n") as f:                              # first: nothing is loaded for a list that cannot be written
            raw = load_outside(a.model.resolve())
            signal.alarm(0)
            print(json.dumps({k: v for k, v in raw.items() if k not in ("modules", "opened_by_python")}, indent=1))
            f.write(json.dumps(raw, indent=1) + "\n")
        return FOUND
    try:
        d = json.loads(a.list.read_text(encoding="utf-8"))
        p = program(d, a.model.resolve())
    except (OSError, ValueError, KeyError, StopIteration) as e:
        print("REFUSED:", e)
        return REFUSED
    print(f"{len(p.files)} files are the pinned ones ({len(d['private'])} of them private); packages {', '.join(d['packages'])}")
    if not a.start and not a.rehearse:
        return FOUND
    bad = reach_problems(d)
    more, r = rehearse(d, p.files) if not bad else ([], {})
    if bad or more:
        print("REFUSED, the start was not tried:\n  " + "\n  ".join(clean(x, d, p.files, a.model) for x in [*bad, *more]))
        return REFUSED
    print(f"the source reaches nothing that is missing; rehearsal: {len(r['programs'])} programs loaded, {r['meshes']} meshes opened")
    if a.rehearse:
        return FOUND
    out = a.result or HERE / "results" / f"g6_compiler_start_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    try:
        f = open(out, "x", encoding="utf-8", newline="\n")                    # first: there is one try, and its result must have a place
    except OSError as e:
        print("REFUSED: the result cannot be written:", type(e).__name__)
        return REFUSED
    said = {"what": "short start of the compiler in its guarded process: loaded only, no plan, no step (UNSCORED)", "begun": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "mujoco": d["mujoco"],
            "list_sha256": GU.sha256(a.list), "guard_sha256": GU.sha256(Path(GU.__file__)), "inside_sha256": GU.CHILD_SHA256}
    with f:
        t = time.monotonic()
        try:
            r = GU.call("loaded", [], p, LIMITS)
        except GU.GuardFailed as e:
            code = NOT_LOADED
            said.update(result="DID NOT LOAD", kind=e.kind, text=clean(str(e), d, p.files, a.model), error_output=clean(e.said, d, p.files, a.model).splitlines(), seconds=round(time.monotonic() - t, 1))
        else:
            far = difference(r.reply, d["load_outside"]["answer"])
            code = FOUND if far == 0 else OTHER_NUMBERS
            said.update(result="LOADED, same numbers as outside" if far == 0 else "LOADED, but other numbers than outside", largest_difference=far, answer=r.reply, seconds=round(r.seconds, 1), peak_mb=round(r.peak_mb))
        said["exit_code"] = code
        f.write(json.dumps(said, indent=1) + "\n")
    print(json.dumps(said, indent=1))
    print("written to", out.name)
    return code


if __name__ == "__main__":
    sys.exit(main())
