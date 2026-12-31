"""D53 T-1: the G6 runner's adapter to the frozen G4 executor (UNSCORED; DRAFT PROPOSAL; NOT IN FORCE).

UNTESTED AGAINST MUJOCO. Every test drives this class with a FAKE ``seq_tour`` module (D53
``fake_seq_tour/seq_tour.py``); the real ``experiments/D28_g4_planner/seq_tour.py`` (G4-frozen) is never imported by
any test.

``SeqTourG6Executor`` has the executor interface ``g6_exec.run_job`` uses (``reset_phase``, ``simulation_started``,
``retry_max_tour``, ``run_tour``, ``teardown``, ``artifact_paths``). It does what ``g6_exec.SeqTourG6Executor`` (D49,
never run) does, as the D49 design ``REAL_EXECUTOR_INTEGRATION.md`` §2 rule 1 says: it imports ``seq_tour`` in the
worker only, exactly as the G4 runner's ``SeqTourExecutor`` does (directory on ``sys.path``, ``import seq_tour``), and
calls only its public P-185 interface ``scored_tour(seed, hold, plan_path, fault=None, fault_op=None,
scored_seeds)``. Nothing is monkey-patched, subclassed or set in the module, with one exception, off by default:
``pose_log=True`` wraps ``TA.CubeReadout.observe`` in this process while the tour runs, to copy the piece poses at each
oracle reading (``pose_log.PoseRecorder``: audit only, the reading is returned unchanged).
Differences (``FACT``, each tested):

  * the ``seq_tour`` directory is an argument (tests point it at the fake; default: the frozen D28 folder), and the
    loaded module must come from that directory (a module of the same name from elsewhere is a load error);
  * before every call the interface is checked: P-185 names present, ``RUNNER_ENV`` and ``SEEDS_OK`` equal the
    runner's copies, ``RETRY_MAX_TOUR`` an int, and ``scored_tour`` accepts the six keywords above (``inspect``);
  * after the tour the result must be ``(dict, dict)`` with array names in ``ARRAY_NAMES`` and the record bound to
    the call (its ``seed``, ``hold``, ``plan`` equal the arguments; ``fault`` None); otherwise ValueError / TypeError,
    which ``run_job`` turns into a failing harness record (after the first control step) or a load error (before);
  * review D53-M2: the record must carry the D42 fields the pinned executor always writes (``carry_logs`` a dict and
    ``online_rules`` with every ``D42_ONLINE_RULE_KEYS`` key). G6 records are smoke, and the frozen
    ``criteria.d42_online_failures`` judges a smoke record without them "as before D42" (P-197 protects scored records
    only), so a G6 record without them (a wrong executor or a lost field) would count as a pass. Here it is a
    ValueError, i.e. a failing harness record. The same holds for what the robot since round 4 writes (P-277):
    ``aim``, ``turn_places`` and the ``online_rules`` keys ``aim`` and ``A7d_fingers``, so that a record of an older robot
    is noticed here and not only by the judge. ``pre_d42_fixture=True`` (TESTS ONLY: records of older robots)
    turns both off; ``real_start`` refuses an executor with it set. A void start (``void`` true) is let through:
    the frozen executor returns before it writes these fields, and both scorers fail such a solve for being void;
  * a trial seed in ``G4_RESERVED_SEEDS`` (28151-28199: G4 PR2, round 3, G4 reserve; G6 uses none of them, G4
    round-3 proposal rev 2 on P-208) is a ValueError before ``scored_tour`` is called (a load error, never a
    record), although ``seq_tour.SEEDS_OK`` admits it; ``g6_exec.g6_config_problems`` already refuses such a list.

Picklable (plain attributes), so the runner can hand it to spawned workers.
"""
from __future__ import annotations

import importlib
import inspect
import sys
from pathlib import Path

from .pose_log import PoseRecorder

INTERFACE = ("reset_phase", "simulation_started", "scored_tour", "RUNNER_ENV", "RETRY_MAX_TOUR", "SEEDS_OK")
SCORED_TOUR_KEYWORDS = ("seed", "hold", "plan_path", "fault", "fault_op", "scored_seeds")
ARRAY_NAMES = ("trace", "signals")                    # G4 run.py ARRAY_NAMES (a D53 test checks the copy)
RUNNER_ENV_COPY = "E9_SCORED_G4_RESULTS"             # seq_tour.RUNNER_ENV (static-parse test)
SEEDS_OK_COPY = ((29875, 29899), (28100, 28199))     # seq_tour.SEEDS_OK (static-parse test)
G4_RESERVED_SEEDS = (28151, 28199)                   # = g6_exec.G4_RESERVED_SEEDS (D53 test); refused in run_tour
FROZEN_DIR_REL = "experiments/D28_g4_planner"
MODULE = "seq_tour"
D42_ONLINE_RULE_KEYS = ("carry_loss", "start_guard_rad", "a_empty_mm")   # criteria.D42_ONLINE_RULES keys (D53 test)
AIM_FIELDS = ("angles_deg", "not_aimed")             # what the robot since round 4 writes under "aim" (P-277)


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


def d42_field_problems(rec: dict) -> list[str]:
    """The D42 fields of a current-executor record (review D53-M2): presence and type only; their values are judged
    by the frozen criteria (``d42_online_failures``)."""
    probs = []
    if not isinstance(rec.get("carry_logs"), dict):
        probs.append("carry_logs missing or not a dict")
    orl = rec.get("online_rules")
    if not isinstance(orl, dict):
        probs.append("online_rules missing or not a dict")
    else:
        miss = [k for k in D42_ONLINE_RULE_KEYS if k not in orl]
        if miss:
            probs.append(f"online_rules lacks the D42 key(s) {miss}")
    return probs


def round4_field_problems(rec: dict) -> list[str]:
    """What the robot since round 4 always writes (P-277): the aiming, the more patient drop check, the places of the turns. Presence and
    form only; G4's judge and the second scorer judge the values."""
    probs, orl, aim = [], rec.get("online_rules"), rec.get("aim")
    if not isinstance(aim, dict) or set(aim) != set(AIM_FIELDS) or not all(isinstance(v, dict) for v in aim.values()):
        probs.append(f"aim missing or without {list(AIM_FIELDS)}")
    if not isinstance(rec.get("turn_places"), dict):
        probs.append("turn_places missing or not a dict")
    if not isinstance(orl, dict) or orl.get("A7d_fingers") is not True:
        probs.append("online_rules[A7d_fingers] is not true")
    if not isinstance(orl, dict) or not isinstance(orl.get("aim"), str):
        probs.append("online_rules[aim] does not name the fixed numbers")
    return probs


class SeqTourG6Executor:
    """The real adapter (UNTESTED against MuJoCo). ``seq_tour_dir``: the folder holding ``seq_tour.py``.
    ``pre_d42_fixture``: TESTS ONLY (records of older robots are accepted; see the module docstring).
    ``pose_log``: store every piece pose at each oracle reading in the ``trace`` arrays (keys ``cubepose_*``)."""

    def __init__(self, seq_tour_dir, runner_env: str = RUNNER_ENV_COPY, seeds_ok=SEEDS_OK_COPY,
                 pre_d42_fixture: bool = False, pose_log: bool = False):
        self.seq_tour_dir = str(Path(seq_tour_dir).resolve())
        self.runner_env = runner_env
        self.seeds_ok = tuple(tuple(r) for r in seeds_ok)
        self.pre_d42_fixture = bool(pre_d42_fixture)
        self.pose_log = bool(pose_log)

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
        lo, hi = G4_RESERVED_SEEDS
        if isinstance(view.get("seed"), int) and lo <= view["seed"] <= hi:
            raise ValueError(f"seed {view['seed']} lies in G4_RESERVED_SEEDS {lo}-{hi}: G6 uses none of them")
        st = self._mod()
        log = None
        if self.pose_log:
            cls = getattr(getattr(st, "TA", None), "CubeReadout", None)
            if cls is None or "observe" not in vars(cls):
                raise InterfaceError("seq_tour.TA.CubeReadout.observe not found: the piece poses cannot be logged")
            log = PoseRecorder()
            log.install(cls)
        try:
            res = st.scored_tour(seed=view["seed"], hold=view["hold"], plan_path=view["plan_path"], fault=None,
                                 fault_op=None, scored_seeds=guard_seeds)
        finally:
            if log is not None:
                log.uninstall()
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
        if not self.pre_d42_fixture and rec.get("void") is not True:      # a void start ends before these fields exist: a failed solve by both scorers ("5.1 pre-t0")
            d42 = d42_field_problems(rec)
            if d42:
                raise ValueError(f"the tour record lacks the D42 fields ({'; '.join(d42)}): a G6 record is never "
                                 "judged as a pre-D42 record (review D53-M2)")
            r4 = round4_field_problems(rec)
            if r4:
                raise ValueError(f"the tour record is not one of the robot since round 4 ({'; '.join(r4)}): G6 runs with today's robot only (P-277)")
        if log is not None and not rec.get("void"):
            poses, trace = log.arrays(), arrays.get("trace")
            if not isinstance(trace, dict) or set(poses) & set(trace):
                raise TypeError("the tour returned no trace arrays, or arrays named cubepose_*: no place for the pose log")
            arrays = {**arrays, "trace": {**trace, **poses}}
        return rec, arrays

    def teardown(self) -> None:
        try:
            self._mod().TR.MagnetSystem.uninstall()
        except Exception:  # noqa: BLE001
            pass

    def artifact_paths(self) -> list[str]:
        st = self._mod()
        return [str(st.TA.H.M4.table_path(st.TA.H.R.magnet_params_for({})))]
