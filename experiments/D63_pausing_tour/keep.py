"""D63, M4: what a tour that ends in an error leaves behind (PROPOSAL; UNSCORED; 2027-01-01). No MuJoCo.

A tour that was disturbed during a pause ends in ``pause.NotStill``, not in a result. G4's runner (E9 ``run.py``, ``run_job``) turns every exception into an ``exception_record`` without the tour's record; D59's
runner for G5 writes a void record with one line of text. Neither is changed here. ``tour`` takes the place of ``mod.scored_tour`` inside the worker: it first writes record, trace and signals so far into a
folder of D63's own and then lets the same error go on. What G5's runner has to do with it: REPAIRS_2027-01-01.md, section 4.

Kept is what hangs on the pause, so an error BEFORE the first pause leaves only its text, and a hard kill leaves nothing.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import traceback
from pathlib import Path

import numpy as np

from pause import NotStill


def _plain(v):
    return v.tolist() if isinstance(v, np.ndarray) else float(v) if isinstance(v, np.generic) else repr(v)


def _npz(**arrays) -> bytes:
    f = io.BytesIO()
    np.savez_compressed(f, **arrays)
    return f.getvalue()


def write_broken(out: Path, e: BaseException, pause=None, phases=()) -> dict:
    """What had happened until the tour ended early; gives {file: SHA-256}. Every part by itself: one that cannot be written does not take the others with it. Nothing is overwritten."""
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
    for name, make in parts.items():
        try:
            raw = make()
            if raw is None:
                continue
            with open(Path(out) / name, "xb") as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            kept[name] = hashlib.sha256(raw).hexdigest()
        except Exception as x:  # noqa: BLE001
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
    the error gets ``kept`` = {"folder", "files": {name: SHA-256}} and goes on. If they cannot be saved, ``kept`` says so; the error is never replaced by another one."""
    try:
        return mod.scored_tour(**how)
    except BaseException as e:
        try:
            d = _new_folder(folder, tid)
            e.kept = {"folder": str(d), "files": write_broken(d, e, mod.PAUSE, mod.HO.PHASES)}
        except Exception as x:  # noqa: BLE001
            e.kept = {"not_saved": f"{type(x).__name__}: {x}"[:300]}
        raise
