"""D59 W-11: guarded planning process (runtime side; DEVELOPMENT; UNSCORED; 2026-12-22).

  python -B plan_worker.py --readings DIR --out DIR

Reads every ``r<digits>.json`` of DIR (``reading_log``) and writes one planning result per reading, plus WORKER.json. It is
given no other path. A Python audit hook limits it to what it needs:

  while loading  reads: the Python installation, ``src/rubiknetic``, the runtime files of this folder, the frozen planner and its
                 four data files. Everything else is refused
  while planning reads: the readings folder only; writes: the output folder only. No import from disk, process, network, link,
                 rename or delete

A refused access raises ``PermissionError`` and is counted in WORKER.json; one refusal means no planning result is trusted
(the process ends with code 5). MuJoCo is blocked before the first import.

Limits (``FACT``): the hook sees Python-level access only (not a C library that opens files itself), and it does not hide that a
file exists. It is a guard against mistakes, not against hostile code.
"""
from __future__ import annotations

import os
import sys

sys.modules["mujoco"] = None                                         # any import of MuJoCo raises ImportError
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RUNTIME_FILES = ("plan_worker.py", "camera_planner.py", "planner_adapter.py", "reading_log.py")
DATA_FILES = ("experiments/D28_g4_planner/planner.py", "experiments/D22_face_reach/graph.py",
              "experiments/D22_face_reach/results/reach.json", "experiments/D22_face_reach/results/graph.json",
              "experiments/D28_g4_planner/results/coverage_coax_L6.json")
FORBIDDEN_EVENTS = ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty",
                    "socket.", "os.link", "os.symlink", "os.rename", "os.remove", "os.rmdir", "shutil.", "ctypes.dlopen",
                    "urllib.", "ftplib.", "http.")
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC


class Guard:
    def __init__(self, readings: str, out: str):
        self.readings, self.out = os.path.realpath(readings), os.path.realpath(out)
        self.phase = "loading"
        self.refused: list[str] = []
        self.opened: set[str] = set()
        roots = {os.path.realpath(p) for p in (sys.prefix, sys.base_prefix, sys.exec_prefix, os.path.dirname(os.__file__))}
        self.roots = tuple(sorted(roots)) + (os.path.join(REPO, "src", "rubiknetic"),)
        self.files = {os.path.join(HERE, f) for f in RUNTIME_FILES} | {os.path.join(REPO, *f.split("/")) for f in DATA_FILES}
        self.folders = {os.path.dirname(f) for f in self.files} | {os.path.join(REPO, "src")}      # Python lists these to import

    @staticmethod
    def _in(path: str, root: str) -> bool:
        return path == root or path.startswith(root.rstrip(os.sep) + os.sep)

    def _refuse(self, what: str):
        self.refused.append(what)
        raise PermissionError(f"planning guard ({self.phase}): {what}")

    def hook(self, event: str, args) -> None:
        if self.phase == "ended":
            return
        if event == "open":
            path, mode, flags = args
            if not isinstance(path, (str, bytes, os.PathLike)):
                return                                               # an already open file descriptor
            p = os.path.realpath(os.fsdecode(path))
            write = bool((isinstance(mode, str) and set(mode) & set("wax+")) or (isinstance(flags, int) and flags & WRITE_FLAGS))
            if write:
                if self.phase == "planning" and self._in(p, self.out):
                    return
                self._refuse(f"write {p}")
            if self.phase == "planning":
                ok = self._in(p, self.readings)
            else:
                if p.endswith(".pyc") and self._in(p, REPO):         # always the source, never stored bytecode (not counted)
                    raise PermissionError("bytecode in the repository is not used")
                ok = p in self.files or any(self._in(p, r) for r in self.roots)
            if not ok:
                self._refuse(f"read {p}")
            if self._in(p, REPO) and not self._in(p, self.readings):
                self.opened.add(os.path.relpath(p, REPO).replace(os.sep, "/"))
        elif event in ("os.listdir", "os.scandir"):
            p = os.path.realpath(os.fsdecode(args[0] if args[0] is not None else "."))
            if self.phase == "planning" and not self._in(p, self.readings):
                self._refuse(f"list {p}")
            if self.phase == "loading" and p not in self.folders and not any(self._in(p, r) for r in self.roots):
                self._refuse(f"list {p}")
        elif self.phase == "planning" and event == "import":
            self._refuse(f"import {args[0]}")
        elif self.phase == "planning" and any(event.startswith(e) for e in FORBIDDEN_EVENTS):
            self._refuse(f"event {event}")


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[0] != "--readings" or argv[2] != "--out":
        print("usage: plan_worker.py --readings DIR --out DIR", file=sys.stderr)
        return 2
    guard = Guard(argv[1], argv[3])
    if guard._in(guard.out, guard.readings) or guard._in(guard.readings, guard.out):
        print("the two folders must be separate", file=sys.stderr)
        return 2
    sys.addaudithook(guard.hook)
    sys.path[:] = [HERE, os.path.join(REPO, "src")] + [p for p in sys.path[1:] if p]
    import re

    import camera_planner as CP
    import reading_log as RL
    planner = CP.PlanFromReading()
    solved = "U" * 9 + "R" * 9 + "F" * 9 + "D" * 9 + "L" * 9 + "B" * 9
    # a made-up solved cube, seen by two cameras with 27 stickers each: loads what is loaded late
    cams = {c: {"sha256": "0" * 64, "samples": 27} for c in RL.CAMERAS[:2]}
    planner.run(RL.canonical(RL.make("r0", RL.view("KNOWN", "other", solved, solved, "estimate", cams, [1] * 54))))
    guard.phase = "planning"
    n = 0
    try:
        for name in sorted(os.listdir(guard.readings)):
            if not re.fullmatch(r"r\d{1,3}\.json", name):
                raise ValueError(f"{name}: not a reading file")
            with open(os.path.join(guard.readings, name), "rb") as f:
                raw = f.read()
            res = planner.run(raw)
            if res["reading_id"] not in (None, name[:-5]):
                res = {**res, "action": CP.SAFE_STOP, "reason": "file_name_differs_from_reading_id", "plan": None}
            with open(os.path.join(guard.out, name), "xb") as f:
                f.write(RL.canonical(res))
            n += 1
        info = {"schema": "d59-g5-worker-v1", "readings": n, "refused": guard.refused, "files": planner.planner.files,
                "repo_files_opened": sorted(guard.opened), "mujoco_blocked": sys.modules.get("mujoco", 0) is None}
        with open(os.path.join(guard.out, "WORKER.json"), "xb") as f:
            f.write(RL.canonical(info))
    except PermissionError as e:
        guard.phase = "ended"
        print(f"REFUSED: {e}", file=sys.stderr)
        return 5
    guard.phase = "ended"
    return 5 if guard.refused else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
