"""D63, M4: what a tour that ends in an error leaves behind (PROPOSAL; UNSCORED; 2027-01-01). No MuJoCo.

A tour that was disturbed during a pause ends in ``pause.NotStill``, not in a result. G4's runner (E9 ``run.py``, ``run_job``) turns every exception into an ``exception_record`` without the tour's record; D59's
runner for G5 writes a void record with one line of text. Neither is changed here. ``tour`` takes the place of ``mod.scored_tour`` inside the worker: it first writes record, trace and signals so far into a
folder of D63's own and then lets the same error go on. A normal kill (SIGTERM) is saved too; afterwards the process ends by that signal, as without this file. What G5's runner has to do with it: REPAIRS_2027-01-01.md, section 4.

Every tour needs a pause of its own: one that has been used is refused before anything moves. Kept is what hangs on the pause, so an error BEFORE the first pause leaves only its text, and a hard kill leaves nothing.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import signal
import sys
import threading
import traceback
from pathlib import Path

import numpy as np

from pause import NotStill


class Ended(BaseException):
    """SIGTERM. Not an ``Exception``, so that nothing in a tour or a pause takes it for a fault of its own work and goes on."""


def _plain(v):
    return v.tolist() if isinstance(v, np.ndarray) else float(v) if isinstance(v, np.generic) else repr(v)


def _npz(**arrays) -> bytes:
    f = io.BytesIO()
    np.savez_compressed(f, **arrays)
    return f.getvalue()


def write_broken(out: Path, e: BaseException, pause=None, phases=(), failed: dict | None = None) -> dict:
    """What had happened until the tour ended early; gives {file: SHA-256}. Every part by itself: one that cannot be written does not take the others with it. Nothing is overwritten.
    ``failed`` gets {file: reason} for every part that could not be saved whole; what had been written of it is called ``<file>.incomplete``."""
    rec = getattr(e, "record", None) or getattr(pause, "rec", None)
    h = getattr(pause, "h", None)
    text = lambda x: json.dumps(x, indent=1, default=_plain).encode()  # noqa: E731
    parts = {"broken.json": lambda: text({"error": f"{type(e).__name__}: {e}", "where": traceback.format_exception(e), "disturbed_during_a_pause": isinstance(e, NotStill),
                                          "pauses_finished": len(getattr(pause, "rows", None) or [x for x in getattr(pause, "log", []) if "outcome" in x and x["outcome"] != "NOT_STILL"]),
                                          "record_kept": rec is not None, "no_result": True}),
             "record_so_far.json": lambda: None if rec is None else text({k: v for k, v in rec.items() if not k.startswith("_")}),
             "trace_so_far.npz": lambda: None if h is None else _npz(tr=np.array(h.trace), phases=np.array(list(phases))),
             "signals_so_far.npz": lambda: None if h is None else _npz(**h.mon.export())}
    kept = {}
    failed = {} if failed is None else failed
    for name, make in parts.items():
        begun = False
        try:
            raw = make()
            if raw is None:
                continue
            with open(Path(out) / name, "xb") as f:
                begun = True
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            kept[name] = hashlib.sha256(raw).hexdigest()
        except BaseException as x:  # noqa: BLE001  (Ctrl-C too: it ends this part only; the tour is over anyway and its first error goes on)
            failed[name] = f"{type(x).__name__}: {x}"[:300]
            try:
                if begun:
                    os.replace(Path(out) / name, Path(out) / f"{name}.incomplete")
            except OSError as y:
                failed[name] += f"; and the rest of it still has the name of a whole file ({type(y).__name__})"
            print(f"{name} could not be written: {type(x).__name__}: {x}", file=sys.stderr)
    return kept


def _new_folder(folder: Path, tid: str) -> Path:
    for n in range(1, 1000):
        d = Path(folder) / f"{tid}_{n}"
        try:
            d.mkdir(parents=True)
            return d
        except FileExistsError:
            continue
    raise OSError(f"{folder}: no free name for {tid}")


def tour(mod, folder: Path, tid: str, **how):
    """In place of ``mod.scored_tour(**how)``, with the same result. Ends the tour in an error, whatever it is (Ctrl-C too): the parts go into ``folder``/``tid``_1 (or _2, ...; nothing is made without an error),
    the error gets ``kept`` = {"folder", "files": {name: SHA-256}} and goes on. What could not be saved stands in ``kept["not_saved"]`` = {name: reason}; the error is never replaced by another one.

    SIGTERM: only in the main thread and only if nobody else has a handler for it. The parts are saved, then the signal is sent once more with its normal effect. So whoever sent it gets what he wanted, and the
    worker cannot survive it; but nobody gets ``kept``: the folder itself is the trace (REPAIRS_2027-01-01.md, section 4, duty 4)."""
    p = getattr(mod, "PAUSE", None)
    if p is not None and (getattr(p, "log", None) or getattr(p, "rec", None) is not None):
        raise RuntimeError("this pause has been used by an earlier tour; every tour needs a new one")
    asked, mine = [], threading.current_thread() is threading.main_thread() and signal.getsignal(signal.SIGTERM) is signal.SIG_DFL

    def end(*_a):
        if not asked:                                        # a second one while the parts are written changes nothing
            asked.append(True)
            raise Ended("ended from outside (SIGTERM)")
    try:
        if mine:
            signal.signal(signal.SIGTERM, end)
        return mod.scored_tour(**how)
    except BaseException as e:
        kept, failed = {}, {}
        try:
            d = _new_folder(folder, tid)
            kept = {"folder": str(d), "files": write_broken(d, e, mod.PAUSE, mod.HO.PHASES, failed)}
        except BaseException as x:  # noqa: BLE001
            failed["everything"] = f"{type(x).__name__}: {x}"[:300]
        e.kept = {**kept, **({"not_saved": failed} if failed else {})}
        raise
    finally:
        if mine:
            signal.signal(signal.SIGTERM, signal.SIG_DFL)
            if asked:
                sys.stderr.flush()
                os.kill(os.getpid(), signal.SIGTERM)
