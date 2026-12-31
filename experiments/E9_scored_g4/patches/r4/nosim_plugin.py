"""For the trial of the freeze tests only (groups_r4.sh): every environment gate is on, as in tools/freeze_tests.sh, but no simulation step is made.

A call of mj_step (or step1, step2, rollout) in this process or in a process started by a test writes a line into the file NOSIM_MARK and raises. The test that caused it is reported as skipped with the reason "REAL SIMULATION", so
it can be counted apart from every other skip. This file is a pytest plugin and is also copied as sitecustomize.py, so that child processes are blocked, too.
"""
import os
import sys

WHY = "REAL SIMULATION, not run in this trial"


class RealSimulation(RuntimeError):
    pass


def _refuse(*_a, **_k):
    with open(os.environ["NOSIM_MARK"], "a") as f:
        f.write(f"{os.getpid()}\n")
    raise RealSimulation(WHY)


class _Loader:
    def __init__(self, real):
        self.real = real

    def create_module(self, spec):
        return self.real.create_module(spec)

    def exec_module(self, m):
        self.real.exec_module(m)
        for n in ("mj_step", "mj_step1", "mj_step2"):
            setattr(m, n, _refuse)


class _Finder:
    busy = False

    def find_spec(self, name, path=None, target=None):
        if name != "mujoco" or _Finder.busy:
            return None
        import importlib.util
        _Finder.busy = True
        try:
            spec = importlib.util.find_spec(name)
        finally:
            _Finder.busy = False
        if spec and spec.loader:
            spec.loader = _Loader(spec.loader)
        return spec


if os.environ.get("NOSIM_MARK") and not any(type(f).__name__ == "_Finder" for f in sys.meta_path):
    sys.meta_path.insert(0, _Finder())


def _size():
    try:
        return os.path.getsize(os.environ["NOSIM_MARK"])
    except OSError:
        return 0


try:
    import pytest
except ImportError:
    pytest = None
if pytest and os.environ.get("NOSIM_MARK") and __name__ != "sitecustomize":
    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(item, call):
        r = (yield).get_result()
        before, item._nosim = getattr(item, "_nosim", None), _size()
        if call.when == "setup" and before is None:
            before = getattr(item.session, "_nosim", 0)
        item.session._nosim = _size()
        if r.failed and (_size() != before or "RealSimulation" in str(r.longrepr)):
            r.outcome, r.longrepr = "skipped", (str(item.fspath), 0, "Skipped: " + WHY)
            mj = sys.modules.get("mujoco")                       # broken off in the middle, the test left its callbacks (magnets) behind; the next model could not be built
            for n in [n for n in dir(mj) if n.startswith("set_mjcb_")] if mj else []:
                getattr(mj, n)(None)
