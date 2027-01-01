"""D63, M4: what a tour that ends in an error leaves behind (PROPOSAL; UNSCORED; 2027-01-01). No MuJoCo.

A tour that was disturbed during a pause ends in ``pause.NotStill``, not in a result. G4's runner (E9 ``run.py``, ``run_job``) turns every exception into an ``exception_record`` without the tour's record; D59's
runner for G5 writes a void record with one line of text. Neither is changed here. ``tour`` takes the place of ``mod.scored_tour`` inside the worker: it first writes record, trace and signals so far into a
folder of D63's own and then lets the same error go on. A normal kill (SIGTERM) is saved too; afterwards the process ends by that signal, as without this file. What G5's runner has to do with it: REPAIRS_2027-01-01.md, section 4.

Every tour needs a pause of its own: one that has been used is refused before anything moves. Kept is what hangs on the pause, so an error BEFORE the first pause leaves only its text, and a hard kill leaves nothing.
"""
from __future__ import annotations

import hashlib
import io
import itertools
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


def _say(text: str) -> None:
    """To stderr, if anybody still reads it: whoever sent the signal may have gone, and then this must not become an error of its own."""
    try:
        if sys.stderr is not None:                           # None: the process was started without one
            print(text, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


def _on_its_way() -> bool:
    """Called in the handler: is an ``Ended`` being passed on at this moment (somebody clears up in a ``finally`` or has caught it and not let go)?"""
    e, seen = sys.exc_info()[1], set()
    while e is not None and id(e) not in seen:
        if isinstance(e, Ended):
            return True
        seen.add(id(e))
        e = e.__context__
    return False


def _inside(code, frame) -> bool:
    """Was ``code`` being carried out when the signal came? ``frame``: what Python hands to a signal's handler."""
    while frame is not None:
        if frame.f_code is code:
            return True
        frame = frame.f_back
    return False


def write_broken(out: Path, e: BaseException, pause=None, phases=(), failed: dict | None = None, outside: bool = False) -> dict:
    """What had happened until the tour ended early; gives {file: SHA-256}. Every part by itself: one that cannot be written does not take the others with it. Nothing is overwritten.
    ``failed`` gets {file: reason} for every part that could not be saved whole. Every part is written as ``<file>.incomplete`` and gets its name only when it lies whole on the disk, so a hard kill in the
    middle leaves nothing that looks whole either. ``outside``: a SIGTERM was the cause, whatever the error is called by now."""
    rec = getattr(e, "record", None) or getattr(pause, "rec", None)
    h = getattr(pause, "h", None)
    text = lambda x: json.dumps(x, indent=1, default=_plain).encode()  # noqa: E731
    parts = {"broken.json": lambda: text({"error": f"{type(e).__name__}: {e}", "where": traceback.format_exception(e), "disturbed_during_a_pause": isinstance(e, NotStill),
                                          "pauses_finished": len(getattr(pause, "rows", None) or [x for x in getattr(pause, "log", []) if "outcome" in x and x["outcome"] != "NOT_STILL"]),
                                          "record_kept": rec is not None, "ended_from_outside": bool(outside), "no_result": True}),
             "record_so_far.json": lambda: None if rec is None else text({k: v for k, v in rec.items() if not k.startswith("_")}),
             "trace_so_far.npz": lambda: None if h is None else _npz(tr=np.array(h.trace), phases=np.array(list(phases))),
             "signals_so_far.npz": lambda: None if h is None else _npz(**h.mon.export())}
    kept = {}
    failed = {} if failed is None else failed
    for name, make in parts.items():
        try:
            raw = make()
            if raw is None:
                continue
            if (Path(out) / name).exists():
                raise FileExistsError(f"{name} is there already")
            with open(Path(out) / f"{name}.incomplete", "xb") as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            os.replace(Path(out) / f"{name}.incomplete", Path(out) / name)
            kept[name] = hashlib.sha256(raw).hexdigest()
        except BaseException as x:  # noqa: BLE001  (Ctrl-C too: it ends this part only; the tour is over anyway and its first error goes on)
            failed[name] = f"{type(x).__name__}: {x}"[:300]
            _say(f"{name} could not be written: {failed[name]}")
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
    worker cannot survive it; but nobody gets ``kept``: the folder itself is the trace (REPAIRS_2027-01-01.md, section 4, duty 4). A signal that comes while the parts are written changes nothing in them. A second
    one while the first is still being dealt with or on its way out of the tour is only noted (``timeout`` sends two within microseconds: to its child and to the child's group); any other second one (the first was swallowed somewhere) and every third one during the tour ends the process at once. A process that this one has forked ends by the signal as if nothing were installed here."""
    p = getattr(mod, "PAUSE", None)
    if p is not None and (getattr(p, "log", None) or getattr(p, "rec", None) is not None):
        raise RuntimeError("this pause has been used by an earlier tour; every tour needs a new one")
    asked, saving, number, owner, mine = [], [], itertools.count(1), os.getpid(), threading.current_thread() is threading.main_thread() and signal.getsignal(signal.SIGTERM) is signal.SIG_DFL

    def end(_signal=None, frame=None):
        n = next(number)                                     # not the length of ``asked``: another signal can come in the middle of this function
        asked.append(n)
        first = n == 1
        coming = n == 2 and (_on_its_way() or _inside(end.__code__, frame))        # two signals shortly after each other: the parts are not given up for the second
        if os.getpid() != owner or not (first or coming or saving):
            signal.signal(signal.SIGTERM, signal.SIG_DFL)
            os.kill(os.getpid(), signal.SIGTERM)
        elif first and not saving:                           # while the parts are written it is only noted: none of them gets lost by it
            raise Ended("ended from outside (SIGTERM)")

    def save(e):
        saving.append(True)
        kept, failed = {}, {}
        try:
            d = _new_folder(folder, tid)
            kept = {"folder": str(d), "files": write_broken(d, e, mod.PAUSE, mod.HO.PHASES, failed, bool(asked))}
        except BaseException as x:  # noqa: BLE001
            failed["everything"] = f"{type(x).__name__}: {x}"[:300]
        e.kept = {**kept, **({"not_saved": failed} if failed else {})}
    try:
        try:
            if mine:
                signal.signal(signal.SIGTERM, end)
            good = mod.scored_tour(**how)
            saving.append(True)
            return good
        except BaseException as e:
            save(e)
            raise
    except Ended as e:
        if not saving:                                       # the signal came after an error of the tour's own and before its parts were begun
            save(e)
        raise
    finally:
        if mine:
            if signal.getsignal(signal.SIGTERM) is end:      # somebody else's, installed meanwhile, stays
                signal.signal(signal.SIGTERM, signal.SIG_DFL)
            if asked:
                try:
                    sys.stderr.flush()
                except (OSError, ValueError, AttributeError):  # AttributeError: there is no stderr at all
                    pass
                signal.signal(signal.SIGTERM, signal.SIG_DFL)
                os.kill(os.getpid(), signal.SIGTERM)
