"""The process in which ONE G5 tour is flown (simulation side; PROPOSAL; DEVELOPMENT; UNSCORED; 2027-01-01). Started by ``robot_tour.fly`` only.

  python -B tour_worker.py       the job comes as one line of JSON on stdin; questions and the result go out as lines on stdout, everything that anybody prints goes to stderr

It calls D63's ``keep.tour`` in the place of ``mod.scored_tour`` (duty 1) with a NEW pause (duty 10), hands over what was kept and not the error (duty 3), and installs **no handler for SIGTERM** (duty 8): ``keep.tour``
saves at a normal kill and then lets the process die. If the runner dies, this process gets a SIGTERM as well, so that no tour flies on for nobody.

The world "real" is the pausing tour with MuJoCo. It is refused before anything is imported as long as ``pausing_source.ENABLED`` is False. Any other world is "module:class" of a test.
"""
from __future__ import annotations

import ctypes
import importlib
import json
import os
import signal
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
for _p in (HERE, HERE.parent / "D63_pausing_tour"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


class Off(RuntimeError):
    """The pausing tour is switched off."""


def real_world(job: dict):
    import pausing_source as S
    if not S.ENABLED:
        raise Off("the pausing tour is switched off (pausing_source.ENABLED)")
    raise NotImplementedError("the world with MuJoCo is part of W-6: renderer, monitor's hook and injections do not exist yet")


def make_world(job: dict):
    sys.path[:0] = [p for p in job.get("paths") or [] if p not in sys.path]
    if job["world"] == "real":
        return real_world(job)
    module, _, name = job["world"].partition(":")
    return getattr(importlib.import_module(module), name)(job)


def state_from(reading: bytes):
    """The 54 letters that a logged reading stands for, by the one rule of G5 (``reading_log.choose``)."""
    import reading_log as RL
    return RL.choose(RL.parse(reading)).state


def inside(p: Path, folder: Path) -> bool:
    p, folder = Path(p).resolve(), Path(folder).resolve()
    return p == folder or folder in p.parents


def fly(job: dict, send, receive) -> dict:
    """One tour: {"done": {file: SHA-256}} or {"broken", "interruption", "kept"}. ``send`` and ``receive`` are the two lines to the runner."""
    import keep
    import numpy as np
    import pause as P
    import robot_tour as RT
    world = make_world(job)
    if inside(job["kept"], job["run"]):                      # duty 2
        raise ValueError("what is kept of a broken tour must not lie in the run folder")
    asked = [0]

    def ask(moment: dict):
        asked[0] += 1
        send({"ask": asked[0], **moment, "scene": world.scene()})          # ``scene`` is for the side that makes the pictures; the runner never hands it to the reader
        while True:
            x = receive()
            if x is None:
                raise RuntimeError("the runner is gone")
            if x["ticket"] != moment["ticket"]:              # the late answer to a pause whose time was over
                continue
            if x.get("error"):
                raise RuntimeError(x["error"])
            return None if x.get("none") else P.Given(x["plan"], None if x["reading"] is None else x["reading"].encode(), x["solver"], x["ticket"])
    raw = Path(job["plan_path"]).read_bytes()
    try:
        mod = world.load()
        mod.PAUSE = P.Pause(ask, world.state_of, world.globals_of, seconds=job["seconds"], steps=json.loads(raw)["steps"], state_from=state_from, fault=job.get("fault_after_the_pause"))
        rec, arrays = keep.tour(mod, Path(job["kept"]), job["tid"], seed=job["seed"], hold=job["hold"], plan_path=job["plan_path"])
    except Exception as e:  # noqa: BLE001  (Ctrl-C and the end by SIGTERM are no tours that broke)
        return {"broken": f"{type(e).__name__}: {e}"[:300], "interruption": isinstance(e, (MemoryError, OSError)), "kept": getattr(e, "kept", None)}
    finally:
        world.close()
    rec = {**{k: v for k, v in rec.items() if not k.startswith("_")}, "plan_sha256": RT.sha(raw)}
    files = {RT.RECORD: json.dumps(rec, default=lambda v: v.tolist() if hasattr(v, "tolist") else float(v)).encode()}
    for name in ("trace", "signals"):
        if name in arrays:
            files[f"{name}.npz"] = keep._npz(**{k: np.asarray(v) for k, v in arrays[name].items()})
    try:
        for name, b in files.items():
            RT.write_new(Path(job["tour"]) / name, b)
    except OSError as e:
        return {"broken": f"the finished tour could not be written: {type(e).__name__}: {e}"[:300], "interruption": True, "kept": None}
    return {"done": {n: RT.sha(b) for n, b in files.items()}}


def main() -> int:
    parent = os.getppid()
    try:
        ctypes.CDLL(None).prctl(1, signal.SIGTERM)           # PR_SET_PDEATHSIG: a SIGTERM when the runner dies
    except (OSError, AttributeError):
        pass
    if os.getppid() != parent:
        return 4
    out = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)                                            # nobody's print() may look like a line to the runner

    def send(x: dict) -> None:
        out.write(json.dumps(x, default=float).encode() + b"\n")
        out.flush()

    def receive():
        line = sys.stdin.buffer.readline()
        return json.loads(line) if line else None
    job = receive()
    if job is None or os.getppid() != job["runner"]:         # the runner was gone before this process could ask to be told of it
        return 4
    import robot_tour
    held = robot_tour.lock(Path(job["run"]))                 # until this process ends; the next start waits for it
    t = time.monotonic()
    try:
        if held is None:
            raise OSError("another tour of this run has not ended yet")
        x = fly(job, send, receive)
    except Exception as e:  # noqa: BLE001
        x = {"broken": f"{type(e).__name__}: {e}"[:300], "interruption": isinstance(e, (MemoryError, OSError)), "kept": None}
    print(f"{job['tid']}: {'done' if 'done' in x else x['broken']} after {time.monotonic() - t:.1f} s", file=sys.stderr, flush=True)
    send(x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
