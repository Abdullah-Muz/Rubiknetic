"""What happens to a solve that is interrupted (draft v3.1 §5.4; UNSCORED; PROPOSAL; NOT IN FORCE). Standard library only.

Rule, written before any G6 run: a solve interrupted from outside may be started again ONCE, from its beginning, and only with
proof. The interrupted attempt stays in the record of the run and in every report. A solve interrupted without proof, or a
second time, is a failed solve and is not started again. Nobody looks at the tour to decide this: the inputs are machine
facts only, never a result.

Not wired into ``g6_exec`` yet: today a resume starts every trial without a record again, up to six times. Until it is wired, no
G6 run may be resumed (draft v3.1 §10).
"""
from __future__ import annotations

from pathlib import Path

START_FREE_GB, START_STABLE_S = 6.0, 600               # before a solve: this much free for this long (as PR3 start 3)
PAUSE_BELOW_GB, STOP_BELOW_GB, SAMPLE_S = 2.0, 1.0, 30  # during a solve
OWN_LEAK_FACTOR = 1.5                                   # our own memory above this multiple of the plan: our fault
MAX_ATTEMPTS = 2                                        # the first and one restart


def snapshot(proc: Path = Path("/proc")) -> dict:
    """Machine facts stored when a solve begins and again after an interruption (no privileges needed)."""
    vm = dict(x.split()[:2] for x in (Path(proc) / "vmstat").read_text().splitlines() if x.strip())
    mem = dict(x.split(":", 1) for x in (Path(proc) / "meminfo").read_text().splitlines() if ":" in x)
    return {"boot_id": (Path(proc) / "sys/kernel/random/boot_id").read_text().strip(), "oom_kill": int(vm["oom_kill"]),
            "free_gb": int(mem["MemAvailable"].split()[0]) / 1024 ** 2}


def during_solve(free_gb: float) -> str:
    """Every ``SAMPLE_S`` seconds. "pause": the solve's process is halted, simulated time stands still, nothing is lost;
    "stop": the runner ends its own solve before the system kills it, and writes the reading that made it do so."""
    return "stop" if free_gb < STOP_BELOW_GB else "pause" if free_gb < PAUSE_BELOW_GB else "run"


def cause(begun: dict, now: dict, *, runner_stop: bool = False, killed: bool = False, python_error: bool = False,
          free_log_gb: list | None = None, own_peak_gb: float | None = None, planned_peak_gb: float | None = None) -> tuple:
    """("external" | "internal" | "unproven", reason). ``killed``: the worker ended by a signal; ``python_error``: it left an
    exception; ``free_log_gb``: the free-memory readings of the last five minutes."""
    if own_peak_gb is not None and planned_peak_gb is not None and own_peak_gb > OWN_LEAK_FACTOR * planned_peak_gb:
        return "internal", "our own solve used more than 1.5 times its planned memory"
    if python_error:
        return "internal", "the solve ended with an error of its own"
    if begun["boot_id"] != now["boot_id"]:
        return "external", "the machine or WSL was restarted"
    if runner_stop:
        low = [x for x in free_log_gb or [] if x < STOP_BELOW_GB]
        return ("external", "the runner stopped its own solve at low memory, reading logged") if low else (
            "unproven", "the runner stopped the solve, but no low reading was logged")
    low = [x for x in free_log_gb or [] if x < PAUSE_BELOW_GB]
    if killed and now["oom_kill"] > begun["oom_kill"] and low:
        return "external", "killed, the system's out-of-memory counter rose, and free memory was low before"
    return "unproven", "no proof of an outside cause"


def next_step(attempts: list[tuple]) -> tuple[str, str]:
    """``attempts``: the ``cause`` of every interrupted attempt so far, in order. ("restart" | "failed", statement)."""
    if not attempts:
        raise ValueError("no interrupted attempt")
    what, why = attempts[-1]
    if what != "external":
        return "failed", f"attempt {len(attempts)} was interrupted ({why}): failed solve, not started again"
    if len(attempts) >= MAX_ATTEMPTS:
        return "failed", f"interrupted {len(attempts)} times from outside: failed solve, not started again"
    return "restart", f"attempt 1 was interrupted from outside ({why}); restarted once from the beginning; both reported"
