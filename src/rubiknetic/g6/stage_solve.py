"""Stage-aware solve call for G6 (UNSCORED; DRAFT PROPOSAL; pure Python, no MuJoCo).

Why (D49 finding 1, ``FACT``): ``cube_solve.solver.solve`` stops at the first solution of length <= ``target_length``
(``solver.py:357-396``). At the G6 draft's setting (target 20) a 10-move scramble is therefore solved in about 20
moves, not <= 10, which removes the benefit D48 D-4 prices for a short-scramble stage.

This module wraps the solver WITHOUT editing it (``cube_solve`` and ``cube_logic`` are not touched; ``cube_logic`` is
G2-frozen) and adds:

* a per-stage policy (``policy_for_stage``):
    - short random-walk scramble (``random_moves``, L_s <= ``SHORT_MAX`` = 12): target = L_s, phase-1 depth bound
      >= L_s, max length 30 (a timed-out attempt still returns its best solution). ``INFERENCE`` (argument in
      ``guarantee_note``): with the phase-1 depth bound >= L_s and no
      time-out, the two-phase search space contains every canonical solution of length <= L_s, so a solution of at
      most L_s moves is always found (the scramble's inverse is one); a time-out is the only way to miss.
    - random state (``uniform_state``) or a long random walk: target 20 (G6 draft §5.3), max length 30, and a retry
      ladder that raises the phase-1 depth bound and the time bound when the first attempt ends above 20.
* an optional downward iterative deepening (``minimise``): after a solution of length n, ask for <= n - 1 with the
  phase-1 bound >= n - 1; an exhausted search (no time-out) proves no shorter solution exists within the two-phase
  search space with that bound, which by the same argument is every canonical sequence (``proven_minimal``).
* verification by the independent oracle: the solver input is the cubie state derived from the GEOMETRIC model of the
  scramble (``convert.geometric_to_cubie``), and the solution is checked by applying it in BOTH models (cubie tables
  and exact geometry), never by trusting the solver.

Reproducibility: the solver's only bound besides depth is wall-clock time. A result is recorded ``reproducible`` only
if no attempt (including the minimise steps) hit its time bound; otherwise a re-run may differ.

Labels: ``FACT`` = code read / test result; ``INFERENCE`` = argument made here; ``PROPOSAL`` = values for the user.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from rubiknetic.cube_logic import SOLVED, CubieCube, Move, geometric_to_cubie, parse, to_string
from rubiknetic.cube_solve.solver import solve

from .cube import geometric_after

SHORT_MAX = 12                    # random-walk scrambles up to this length use the "short" policy (target = L_s)
RANDOM_STATE_TARGET = 20          # G6 draft §5.3 "target 20"; God's number for the half-turn metric is 20 (not used
                                  # as a proof here; a miss is reported, not hidden)


@dataclass(frozen=True)
class Attempt:
    max_phase1_depth: int
    timeout_s: float


@dataclass(frozen=True)
class StagePolicy:
    """PROPOSAL values; the user fixes them in the G6 pre-registration."""

    name: str
    target_length: int
    max_length: int
    ladder: tuple[Attempt, ...]
    minimise: bool = False
    minimise_timeout_s: float = 60.0
    notes: str = ""

    def __post_init__(self):
        if not self.ladder:
            raise ValueError("ladder must have at least one attempt")
        if self.target_length < 0 or self.max_length < self.target_length:
            raise ValueError("need 0 <= target_length <= max_length")

    def to_record(self) -> dict:
        d = asdict(self)
        d["ladder"] = [asdict(a) for a in self.ladder]
        return d

    @classmethod
    def from_record(cls, d: dict) -> "StagePolicy":
        return cls(**{**d, "ladder": tuple(Attempt(**a) for a in d["ladder"])})


def policy_for_stage(kind: str, scramble_length: int | None = None, minimise: bool = False,
                     short_timeout_s: float = 120.0) -> StagePolicy:
    """The stage rule (PROPOSAL):
    * ``random_moves`` with L_s <= SHORT_MAX: target = L_s, max length 30; phase-1 bound max(12, L_s); attempts
      ``short_timeout_s`` then 5x that (FACT, D49 probe: p50 0.01-0.1 s, max 2.8 s at L_s = 8-10; at L_s = 12 one
      draw of 13 needed more than 120 s with max length 12, see the D49 README);
    * ``random_moves`` with L_s > SHORT_MAX, and ``uniform_state``: target min(L_s, 20) (20 for uniform), max length
      30, ladder (12, 30 s) -> (13, 60 s) -> (14, 120 s)."""
    if kind == "random_moves":
        if not (isinstance(scramble_length, int) and scramble_length >= 0):
            raise ValueError("random_moves needs a scramble length >= 0")
        if scramble_length <= SHORT_MAX:
            d = max(12, scramble_length)
            return StagePolicy(f"short_L{scramble_length}", scramble_length, 30,
                               (Attempt(d, short_timeout_s), Attempt(d, 5 * short_timeout_s)), minimise=minimise,
                               notes="target = scramble length; phase-1 bound >= L_s guarantees a hit absent a "
                                     "time-out (INFERENCE, guarantee_note); max length 30 so that a timed-out "
                                     "attempt still returns its best solution; second attempt with 5x the time")
        target = min(scramble_length, RANDOM_STATE_TARGET)
    elif kind == "uniform_state":
        if scramble_length is not None:
            raise ValueError("uniform_state takes no scramble length")
        target = RANDOM_STATE_TARGET
    else:
        raise ValueError(f"unknown scramble kind {kind!r}")
    return StagePolicy(f"random_state_t{target}", target, 30,
                       (Attempt(12, 30.0), Attempt(13, 60.0), Attempt(14, 120.0)), minimise=minimise,
                       notes="target 20 (G6 draft §5.3); retry ladder raises the phase-1 bound and time bound")


def guarantee_note() -> str:
    """INFERENCE (written from solver.py's _search, lines 275-354): let S be a solution of length n written in the
    solver's canonical move order (no two turns of one face in a row; U before D, R before L, F before B -- any
    sequence can be rewritten so without getting longer). Split S = P + Q where Q is the longest suffix of G1 moves
    (U, D, R2, L2, F2, B2 and their variants). The state after P is in G1 (Q stays in G1 and ends solved), P is empty
    or ends with a non-G1 move, and |P| <= n. Phase 1 enumerates every canonical path of exact length d1 for d1 up to
    max_phase1_depth whose admissible (BFS) heuristic allows it, so with max_phase1_depth >= n it reaches P; phase 2
    then finds a G1 completion of length <= |Q| (admissible BFS tables). Hence, with max_length >= n and no time-out,
    some solution of length <= n is returned. Not checked by a proof assistant; checked empirically by the tests."""
    return guarantee_note.__doc__


def _attempt_record(a: Attempt, max_length: int, target: int, r) -> dict:
    return {"max_phase1_depth": a.max_phase1_depth, "timeout_s": a.timeout_s, "max_length": max_length,
            "target_length": target, "status": r.status, "length": r.length, "timed_out": r.timed_out,
            "elapsed_s": round(r.elapsed_s, 4), "nodes": r.nodes, "reason": r.reason,
            "solution": None if r.moves is None else to_string(r.moves)}


def verify_solution(scramble_moves: list[Move] | str | None, state: CubieCube, solution: list[Move] | str,
                    geometric_moves: list[Move] | str | None = None) -> dict:
    """Independent-oracle check: state o solution = identity in the cubie model, and (when a move sequence realising
    the state is known) in the geometric model applied from that sequence's exact geometry."""
    sol = parse(solution) if isinstance(solution, str) else list(solution)
    seq = scramble_moves if scramble_moves is not None else geometric_moves
    out = {"cubie_solved": state.apply_all(sol) == SOLVED, "geometric_solved": None, "geometric_input_agrees": None}
    if seq is not None:
        g = geometric_after(seq)
        out["geometric_input_agrees"] = geometric_to_cubie(g) == state
        out["geometric_solved"] = bool(g.apply_all(sol).is_solved())
    out["ok"] = bool(out["cubie_solved"] and out["geometric_solved"] is not False
                     and out["geometric_input_agrees"] is not False)
    return out


def stage_solve(state: CubieCube, policy: StagePolicy, scramble_moves: list[Move] | str | None = None) -> dict:
    """Solve ``state`` under ``policy``. With ``scramble_moves`` (a sequence realising the state), the solver input is
    re-derived from the geometric model and the solution is checked in both models.

    Returns a JSON-clean record: status TARGET_MET / TARGET_MISSED / NOT_FOUND, solution, length, attempts,
    reproducible, minimise block, verification."""
    t0 = time.perf_counter()
    solver_input = state
    if scramble_moves is not None:
        g_in = geometric_to_cubie(geometric_after(scramble_moves))
        if g_in != state:
            raise ValueError("scramble moves do not realise the given state (geometric model)")
        solver_input = g_in                         # the solver sees the geometric model's reading of the scramble
    attempts, best = [], None
    for a in policy.ladder:
        r = solve(solver_input, max_length=policy.max_length, timeout_s=a.timeout_s,
                  target_length=policy.target_length, max_phase1_depth=a.max_phase1_depth)
        attempts.append(_attempt_record(a, policy.max_length, policy.target_length, r))
        if r.moves is not None and (best is None or len(r.moves) < len(best)):
            best = list(r.moves)
        if best is not None and len(best) <= policy.target_length:
            break
    mini = {"requested": policy.minimise, "steps": [], "proven_minimal": None}
    if best is not None and policy.minimise and len(best) <= policy.target_length:
        while len(best) > 0:
            t = len(best) - 1
            r = solve(solver_input, max_length=t, timeout_s=policy.minimise_timeout_s, target_length=t,
                      max_phase1_depth=max(12, t))
            mini["steps"].append(_attempt_record(Attempt(max(12, t), policy.minimise_timeout_s), t, t, r))
            if r.moves is not None:
                best = list(r.moves)
                continue
            mini["proven_minimal"] = not r.timed_out        # exhausted search (INFERENCE, guarantee_note)
            break
        else:
            mini["proven_minimal"] = True                    # length 0: solved cube
    if best is None:
        status = "NOT_FOUND"
    else:
        status = "TARGET_MET" if len(best) <= policy.target_length else "TARGET_MISSED"
    timed = any(x["timed_out"] for x in attempts + mini["steps"])
    out = {"policy": policy.to_record(), "status": status, "solution": None if best is None else to_string(best),
           "length": None if best is None else len(best), "attempts": attempts, "n_attempts": len(attempts),
           "minimise": mini, "reproducible": not timed, "elapsed_s": round(time.perf_counter() - t0, 4),
           "verification": None}
    if best is not None:
        out["verification"] = verify_solution(scramble_moves, state, best)
        if not out["verification"]["ok"]:
            out["status"] = "VERIFICATION_FAILED"
    return out


@dataclass
class LengthSummary:
    """Length distribution over many stage solves (for reports)."""

    n: int = 0
    hist: dict = field(default_factory=dict)
    statuses: dict = field(default_factory=dict)
    attempts_hist: dict = field(default_factory=dict)
    times: list = field(default_factory=list)
    not_reproducible: int = 0
    proven_minimal: int = 0

    def add(self, rec: dict) -> None:
        self.n += 1
        if rec["length"] is not None:
            self.hist[rec["length"]] = self.hist.get(rec["length"], 0) + 1
        self.statuses[rec["status"]] = self.statuses.get(rec["status"], 0) + 1
        self.attempts_hist[rec["n_attempts"]] = self.attempts_hist.get(rec["n_attempts"], 0) + 1
        self.times.append(rec["elapsed_s"])
        self.not_reproducible += not rec["reproducible"]
        self.proven_minimal += bool(rec["minimise"]["proven_minimal"])

    def to_record(self) -> dict:
        ts = sorted(self.times)
        lens = [k for k, v in self.hist.items() for _ in range(v)]
        q = (lambda f: ts[min(len(ts) - 1, int(f * len(ts)))]) if ts else (lambda f: None)
        return {"n": self.n, "length_hist": dict(sorted(self.hist.items())),
                "length_mean": round(sum(lens) / len(lens), 3) if lens else None,
                "length_min": min(lens) if lens else None, "length_max": max(lens) if lens else None,
                "statuses": self.statuses, "attempts_hist": dict(sorted(self.attempts_hist.items())),
                "time_s": {"mean": round(sum(ts) / len(ts), 3) if ts else None, "p50": q(0.5), "p95": q(0.95),
                           "max": ts[-1] if ts else None},
                "not_reproducible": self.not_reproducible, "proven_minimal": self.proven_minimal}
