"""A tiny test: does real MuJoCo live in the compiler's guard? (UNSCORED; PROPOSAL; recommended in the fourth look 2277faec; G6_COMPILER_GUARD_2026-12-24.md, section 9)

  python -B g6_mujoco_tiny.py              shows what would be run and compares the files; nothing is started
  python -B g6_mujoco_tiny.py --run        THE TEST. Needs the user's yes: it loads MuJoCo twice with a made-up model, once OUTSIDE the guard for the numbers and once inside. No robot, compiler, planner,
                                           private file, step or picture. One try for each command

Outcomes, fixed beforehand. The code is the exit code:
   0  SAME     inside answered with the same numbers as outside, to the last digit
  31  ENDED    the guarded process ended; the result names the forbidden call or the error, and how far it came (four stages)
  32  REFUSED  nothing was loaded: another simulation of this project runs, too little memory, a changed file, no place for the result
  33  OTHER    it answered, but with other numbers; the result says how much and in which part
  34  OUTSIDE  the ordinary load outside did not work: the made-up model is wrong. The guard was not tried, so this says nothing about it
Limits: 60 s and 500 MB inside, 60 s and 2,000 MB outside. The result is printed and written to a new file."""
from __future__ import annotations

import argparse
import json
import math
import os
import resource
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_compiler_start as CS  # noqa: E402
import g6_guard as GU  # noqa: E402

INSIDE = "experiments/D49_g6_offline/g6_mujoco_tiny_inside.py"
FILES = ("experiments/D49_g6_offline/g6_compile_inside.py", "experiments/D49_g6_offline/g6_compile.py", "experiments/D49_g6_offline/d49_readonly.py", "src/rubiknetic/__init__.py",
         *(f"src/rubiknetic/cube_logic/{f}.py" for f in ("__init__", "convert", "cubie", "geometric", "notation", "observe", "scramble", "transitions")))      # one_thread and no_timer, and what they hang on
LIMITS, OUTSIDE_SECONDS, OUTSIDE_MB = GU.Limits(60, 500), 60, 2000
SAME, ENDED, REFUSED, OTHER, OUTSIDE = 0, 31, 32, 33, 34
XML = """<mujoco model="tiny">
  <compiler angle="radian" autolimits="true" meshdir=".."/>
  <option integrator="implicitfast"/>
  <default>
    <default class="tiny">
      <geom type="mesh" material="grey" friction="0.8 0.005 0.0001"/>
      <joint damping="1" armature="0.1" frictionloss="0.1"/>
      <site size="0.001"/>
    </default>
  </default>
  <asset>
    <material name="grey" rgba="0.6 0.6 0.6 1"/>
    <mesh name="ell" file="shapes/ell.stl"/>
    <mesh name="egg" file="shapes/egg.obj"/>
  </asset>
  <worldbody>
    <body name="base" childclass="tiny">
      <inertial pos="0 0 0" mass="1" diaginertia="0.01 0.01 0.01"/>
      <geom name="base_ell" mesh="ell"/>
      <body name="link" pos="0 0 0.03">
        <inertial pos="0 0 0" mass="1" diaginertia="0.01 0.01 0.01"/>
        <joint name="turn" axis="0 0 1" range="-3.1 3.1"/>
        <geom name="link_egg" mesh="egg"/>
        <body name="hand" pos="0.03 0 0.09">
          <inertial pos="0 0 0" mass="0.5" diaginertia="0.001 0.001 0.001"/>
          <joint name="tilt" axis="0 1 0" range="-1 1"/>
          <geom name="pad" type="box" size="0.02 0.02 0.02" mass="0.01"/>
          <site name="tip" pos="0 0 0.02"/>
          <body name="left_finger" pos="0 0.012 0.03">
            <inertial pos="0 0 0" mass="0.05" diaginertia="0.0001 0.0001 0.0001"/>
            <joint name="left" axis="1 0 0" range="0 0.8"/>
            <geom name="left_ell" mesh="ell" contype="0" conaffinity="0"/>
          </body>
          <body name="right_finger" pos="0 -0.012 0.03">
            <inertial pos="0 0 0" mass="0.05" diaginertia="0.0001 0.0001 0.0001"/>
            <joint name="right" axis="1 0 0" range="0 0.8"/>
            <geom name="right_ell" mesh="ell" contype="0" conaffinity="0"/>
          </body>
        </body>
      </body>
    </body>
  </worldbody>
  <contact>
    <exclude body1="base" body2="hand"/>
  </contact>
  <equality>
    <connect body1="left_finger" body2="right_finger" anchor="0 0 0" solref="0.005 1"/>
    <joint joint1="left" joint2="right" polycoef="0 1 0 0 0"/>
  </equality>
  <tendon>
    <fixed name="split">
      <joint joint="left" coef="0.5"/>
      <joint joint="right" coef="0.5"/>
    </fixed>
  </tendon>
  <actuator>
    <general name="turn" joint="turn" biastype="affine" gainprm="10" biasprm="0 -10 -1" ctrlrange="-3.1 3.1" forcerange="-5 5"/>
    <general name="grip" tendon="split" biastype="affine" gainprm="10" biasprm="0 -10 -1" ctrlrange="0 0.8" forcerange="-5 5"/>
  </actuator>
  <keyframe>
    <key name="home" qpos="0 0 0 0" ctrl="0 0"/>
  </keyframe>
</mujoco>
"""


# ---- the made-up model ---------------------------------------------------------------------------------------------------------------------------------------------------------
def ell() -> tuple[list, list]:
    """An L of 30 x 30 x 10 mm: its hull is another shape than itself. Corners, and triangles that look outwards."""
    flat = [(0, 0), (0.03, 0), (0.03, 0.01), (0.01, 0.01), (0.01, 0.03), (0, 0.03)]
    v = [(x, y, z) for z in (0.0, 0.01) for x, y in flat]
    top = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
    return v, [t[::-1] for t in top] + [tuple(i + 6 for i in t) for t in top] + [t for i in range(6) for j in [(i + 1) % 6] for t in ((i, j, j + 6), (i, j + 6, i + 6))]


def egg(rings: int = 11, around: int = 20) -> tuple[list, list]:
    """An egg of about 100 mm with 222 corners, none of them on a common plane by chance: work for the hull."""
    v = [(0.0, 0.0, -0.05)]
    for i in range(1, rings + 1):
        a = math.pi * i / (rings + 1)
        r = 0.05 * math.sin(a) * (1 - 0.15 * math.cos(a))
        v += [(round(r * math.cos(2 * math.pi * j / around), 9), round(0.9 * r * math.sin(2 * math.pi * j / around), 9), round(-0.05 * math.cos(a), 9)) for j in range(around)]
    v.append((0.0, 0.0, 0.05))
    at, last = lambda i, j: 1 + i * around + j % around, len(v) - 1  # noqa: E731
    f = [(0, at(0, j + 1), at(0, j)) for j in range(around)] + [(last, at(rings - 1, j), at(rings - 1, j + 1)) for j in range(around)]
    return v, f + [t for i in range(rings - 1) for j in range(around) for t in ((at(i, j), at(i, j + 1), at(i + 1, j + 1)), (at(i, j), at(i + 1, j + 1), at(i + 1, j)))]


def _normal(a, b, c) -> tuple:
    u, w = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
    n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    s = math.sqrt(sum(x * x for x in n))
    return tuple(x / s for x in n)


def made_up_files() -> dict:
    """{name inside: bytes}: the text, a binary STL and an OBJ with normals, as the robot has both."""
    v, f = ell()
    stl = b"made up for a test".ljust(80, b" ") + struct.pack("<I", len(f)) + b"".join(struct.pack("<12fH", *_normal(*(v[i] for i in t)), *(x for i in t for x in v[i]), 0) for t in f)
    v, f = egg()
    lines = ["# made up for a test", *(f"v {x:.9f} {y:.9f} {z:.9f}" for x, y, z in v), *("vn {:.6f} {:.6f} {:.6f}".format(*_normal(*(v[i] for i in t))) for t in f),
             *("f " + " ".join(f"{i + 1}//{n}" for i in t) for n, t in enumerate(f, 1))]
    return {"tiny/generated/tiny.xml": XML.encode(), "tiny/shapes/ell.stl": stl, "tiny/shapes/egg.obj": ("\n".join(lines) + "\n").encode()}


# ---- the two runs --------------------------------------------------------------------------------------------------------------------------------------------------------------------
def lay_out(folder: Path, d: dict) -> dict:
    """The same files at the same places for both runs. {name: (file, SHA-256)}; ``ValueError`` if a program is not the one of the compiler's list."""
    out = {}
    for n in (*FILES, INSIDE):
        src = CS.INSTEAD if n == CS.GENERATOR else CS.REPO / n
        if n != INSIDE and GU.sha256(src) != d["files"][n]:
            raise ValueError(f"{n} is not the file of the compiler's list")
        out[n] = src.read_bytes()
    out |= made_up_files()
    for n, raw in out.items():
        (folder / n).parent.mkdir(parents=True, exist_ok=True)
        (folder / n).write_bytes(raw)
    return {n: (str(folder / n), GU.sha256(folder / n)) for n in out}


def program(files: dict, d: dict) -> GU.Program:
    """As ``g6_compiler_start.program``: the same packages, library modules, folders and settings; only other files."""
    site = Path(next(p for p in sys.path if p.endswith("site-packages")))
    return GU.Program("g6_mujoco_tiny_inside", files, tuple(d["program_path"]), tuple(str(site / p) for p in d["packages"]), tuple(d["preload"]), disk=True)


ORDINARY = "import json, sys\nsys.path[:0] = sys.argv[1:]\nimport g6_mujoco_tiny_inside as T\nprint(json.dumps(T.prepare()['loaded']()))\n"


def outside(folder: Path, d: dict, extra: tuple = ()) -> tuple[dict | None, dict]:
    """(answer or None, report): an ordinary Python process, no guard."""
    def limit():
        resource.setrlimit(resource.RLIMIT_DATA, (OUTSIDE_MB << 20, OUTSIDE_MB << 20))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    t = time.monotonic()
    try:
        p = subprocess.run([sys.executable, "-B", "-c", ORDINARY, *(str(folder / x) for x in (*d["program_path"], *extra))], cwd=folder, capture_output=True, text=True, timeout=OUTSIDE_SECONDS, preexec_fn=limit,
                           env={"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONHASHSEED": "0"})
        answer = json.loads(p.stdout) if p.returncode == 0 else None
        words = p.stderr
    except (subprocess.TimeoutExpired, ValueError) as e:
        answer, words = None, type(e).__name__
    report = {"seconds": round(time.monotonic() - t, 1), "peak_mb": round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024)}
    return answer, report if answer else {**report, "error_output": CS.clean(words, {"private": []}, {}, folder).splitlines()[-8:]}


def differences(a: dict, b: dict) -> dict:
    """{part: largest difference, or None where the form or a word differs}, only parts that differ."""
    parts = {k: CS.difference(a.get(k), b.get(k)) for k in sorted({*a, *b})}
    return {k: v for k, v in parts.items() if v != 0}


def run(out: Path, d: dict, extra: dict | None = None) -> int:
    """``extra``: files of a stand-in for MuJoCo, for the tests."""
    said = {"what": "tiny made-up model, real MuJoCo outside and inside the guard; no robot, compiler, planner, private file or step (UNSCORED)", "begun": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "mujoco": d["mujoco"], "guard_sha256": GU.sha256(Path(GU.__file__)), "inside_sha256": GU.CHILD_SHA256}
    with open(out, "x", encoding="utf-8", newline="\n") as f, tempfile.TemporaryDirectory(prefix="g6_tiny_") as t:
        folder = Path(t)
        files = lay_out(folder, d)
        p = program(files, d)
        if extra:
            for n, raw in extra.items():
                (folder / n).parent.mkdir(parents=True, exist_ok=True)
                (folder / n).write_text(raw)
                files[n] = (str(folder / n), GU.sha256(folder / n))
            p = GU.Program(p.module, files, (*p.program_path, "standin"), GU.package_folders("numpy", "scipy"), p.preload, disk=True)
        said["model_sha256"] = {n: h for n, (_, h) in files.items() if n.startswith("tiny/")}
        want, said["outside"] = outside(folder, d, ("standin",) if extra else ())
        why = CS.busy()
        if want is None:
            code = OUTSIDE
        elif why:                                                              # one may have begun meanwhile
            code, said["refused"] = REFUSED, f"before the guarded run: {why}"
        else:
            begin = time.monotonic()
            try:
                r = GU.call("loaded", [], p, LIMITS)
            except GU.GuardFailed as e:
                code = ENDED
                said["inside"] = {"kind": e.kind, "text": CS.clean(str(e), {"private": []}, {}, folder), "error_output": CS.clean(e.said, {"private": []}, {}, folder).splitlines(), "seconds": round(time.monotonic() - begin, 1)}
            else:
                far = differences(want, r.reply)
                code = OTHER if far else SAME
                said["inside"] = {"seconds": round(r.seconds, 1), "peak_mb": round(r.peak_mb), "differs": far, "pairs_that_met": r.reply["after"]["pairs"], "same_before_and_after_ready": r.reply["before"] == r.reply["after"]}
                if far:
                    said["answers"] = {"outside": want, "inside": r.reply}
        said["result"], said["exit_code"] = {SAME: "SAME", ENDED: "ENDED", REFUSED: "REFUSED", OTHER: "OTHER", OUTSIDE: "OUTSIDE"}[code], code
        f.write(json.dumps(said, indent=1) + "\n")
    print(json.dumps(said, indent=1))
    print("written to", out.name)
    return code


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--result", type=Path, help="where the result is written (a new file)")
    a = ap.parse_args(argv)
    try:
        d = json.loads(CS.LIST.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory(prefix="g6_tiny_") as t:
            files = lay_out(Path(t), d)
            program(files, d)
    except (OSError, ValueError, KeyError, StopIteration) as e:
        print("REFUSED:", e)
        return REFUSED
    print(f"{len(files)} files, 3 of them the made-up model ({sum(len(x) for x in made_up_files().values()) >> 10} KB); limits {LIMITS.seconds} s and {LIMITS.megabytes} MB")
    if not a.run:
        print("nothing was started; --run loads MuJoCo and needs the user's yes")
        return SAME
    why = CS.busy()
    if why:
        print("REFUSED:", why)
        return REFUSED
    try:
        return run(a.result or HERE / "results" / f"g6_mujoco_tiny_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json", d)
    except FileExistsError:
        print("REFUSED: the result file exists")
        return REFUSED


if __name__ == "__main__":
    sys.exit(main())
