"""D53 T-1: the G6 runner's adapter to the frozen G4 executor (UNSCORED; DRAFT PROPOSAL; NOT IN FORCE).

UNTESTED AGAINST MUJOCO. Every test drives this class with a FAKE ``seq_tour`` module (D53
``fake_seq_tour/seq_tour.py``); the real ``experiments/D28_g4_planner/seq_tour.py`` (G4-frozen) is never imported by
any test.

``SeqTourG6Executor`` has the executor interface ``g6_exec.run_job`` uses (``reset_phase``, ``simulation_started``,
``retry_max_tour``, ``run_tour``, ``teardown``, ``artifact_paths``). It does what ``g6_exec.SeqTourG6Executor`` (D49,
never run) does, as the D49 design ``REAL_EXECUTOR_INTEGRATION.md`` §2 rule 1 says: it imports ``seq_tour`` in the
worker only, exactly as the G4 runner's ``SeqTourExecutor`` does (directory on ``sys.path``, ``import seq_tour``), and
calls only its public P-185 interface ``scored_tour(seed, hold, plan_path, fault=None, fault_op=None,
scored_seeds)``. Nothing is monkey-patched, subclassed or set in the module. Differences (``FACT``, each tested):

  * the ``seq_tour`` directory is an argument (tests point it at the fake; default: the frozen D28 folder), and the
    loaded module must come from that directory (a module of the same name from elsewhere is a load error);
  * before every call the interface is checked: P-185 names present, ``RUNNER_ENV`` and ``SEEDS_OK`` equal the
    runner's copies, ``RETRY_MAX_TOUR`` an int, and ``scored_tour`` accepts the six keywords above (``inspect``);
  * after the tour the result must be ``(dict, dict)`` with array names in ``ARRAY_NAMES`` and the record bound to
    the call (its ``seed``, ``hold``, ``plan`` equal the arguments; ``fault`` None); otherwise ValueError / TypeError,
    which ``run_job`` turns into a failing harness record (after the first control step) or a load error (before).

Picklable (plain attributes), so the runner can hand it to spawned workers.
"""
from __future__ import annotations

import importlib
import inspect
import sys
from pathlib import Path

INTERFACE = ("reset_phase", "simulation_started", "scored_tour", "RUNNER_ENV", "RETRY_MAX_TOUR", "SEEDS_OK")
SCORED_TOUR_KEYWORDS = ("seed", "hold", "plan_path", "fault", "fault_op", "scored_seeds")
ARRAY_NAMES = ("trace", "signals")                    # G4 run.py ARRAY_NAMES (a D53 test checks the copy)
RUNNER_ENV_COPY = "E9_SCORED_G4_RESULTS"             # seq_tour.RUNNER_ENV (static-parse test)
SEEDS_OK_COPY = ((29875, 29899), (28100, 28199))     # seq_tour.SEEDS_OK (static-parse test)
FROZEN_DIR_REL = "experiments/D28_g4_planner"
MODULE = "seq_tour"


class InterfaceError(RuntimeError):
    """seq_tour lacks the P-185 interface or differs from the runner's copies (a load error, never a record)."""


def interface_problems(mod, runner_env: str = RUNNER_ENV_COPY, seeds_ok=SEEDS_OK_COPY) -> list[str]:
    probs = [f"seq_tour lacks {n}" for n in INTERFACE if not hasattr(mod, n)]
    if probs:
        return probs
    if mod.RUNNER_ENV != runner_env:
        probs.append(f"seq_tour.RUNNER_ENV {mod.RUNNER_ENV!r} != {runner_env!r}")
    try:
        ok = tuple(tuple(int(x) for x in r) for r in mod.SEEDS_OK)
    except (TypeError, ValueError):
        ok = None
    if ok != tuple(tuple(r) for r in seeds_ok):
        probs.append(f"seq_tour.SEEDS_OK {mod.SEEDS_OK!r} != {seeds_ok!r}")
    if not isinstance(mod.RETRY_MAX_TOUR, int) or isinstance(mod.RETRY_MAX_TOUR, bool):
        probs.append(f"seq_tour.RETRY_MAX_TOUR {mod.RETRY_MAX_TOUR!r} is not an int")
    try:
        params = inspect.signature(mod.scored_tour).parameters
        missing = [k for k in SCORED_TOUR_KEYWORDS if k not in params]
        if missing:
            probs.append(f"seq_tour.scored_tour has no parameter(s) {missing}")
    except (TypeError, ValueError) as e:
        probs.append(f"seq_tour.scored_tour signature unreadable: {e}")
    return probs


class SeqTourG6Executor:
    """The real adapter (UNTESTED against MuJoCo). ``seq_tour_dir``: the folder holding ``seq_tour.py``."""

    def __init__(self, seq_tour_dir, runner_env: str = RUNNER_ENV_COPY, seeds_ok=SEEDS_OK_COPY):
        self.seq_tour_dir = str(Path(seq_tour_dir).resolve())
        self.runner_env = runner_env
        self.seeds_ok = tuple(tuple(r) for r in seeds_ok)

    def _mod(self):
        mod = sys.modules.get(MODULE)
        if mod is None:
            if self.seq_tour_dir not in sys.path:
                sys.path.insert(0, self.seq_tour_dir)
            mod = importlib.import_module(MODULE)
        where = Path(getattr(mod, "__file__", "") or "").resolve().parent
        if str(where) != self.seq_tour_dir:
            raise InterfaceError(f"seq_tour is loaded from {where}, not from {self.seq_tour_dir}")
        probs = interface_problems(mod, self.runner_env, self.seeds_ok)
        if probs:
            raise InterfaceError("; ".join(probs))
        return mod

    def reset_phase(self) -> None:
        try:
            self._mod().reset_phase()
        except Exception:  # noqa: BLE001  (an import / interface failure surfaces again in run_tour, before a step)
            pass

    def simulation_started(self) -> bool:
        try:
            return bool(self._mod().simulation_started())
        except Exception:  # noqa: BLE001
            return False

    def retry_max_tour(self) -> int:
        return int(self._mod().RETRY_MAX_TOUR)

    def run_tour(self, view: dict, guard_seeds) -> tuple[dict, dict]:
        st = self._mod()
        res = st.scored_tour(seed=view["seed"], hold=view["hold"], plan_path=view["plan_path"], fault=None,
                             fault_op=None, scored_seeds=guard_seeds)
        if not (isinstance(res, tuple) and len(res) == 2 and isinstance(res[0], dict) and isinstance(res[1], dict)):
            raise TypeError(f"seq_tour.scored_tour returned {type(res).__name__}, not (record, arrays)")
        rec, arrays = res
        extra = sorted(set(arrays) - set(ARRAY_NAMES))
        if extra:
            raise TypeError(f"seq_tour.scored_tour returned arrays {extra} outside {ARRAY_NAMES}")
        bad = [k for k, want in (("seed", view["seed"]), ("hold", view["hold"]), ("plan", str(view["plan_path"])))
               if rec.get(k) != want]
        if rec.get("fault") is not None:
            bad.append("fault")
        if bad:
            raise ValueError(f"the tour record is not bound to the call: {bad} differ")
        return rec, arrays

    def teardown(self) -> None:
        try:
            self._mod().TR.MagnetSystem.uninstall()
        except Exception:  # noqa: BLE001
            pass

    def artifact_paths(self) -> list[str]:
        st = self._mod()
        return [str(st.TA.H.M4.table_path(st.TA.H.R.magnet_params_for({})))]
