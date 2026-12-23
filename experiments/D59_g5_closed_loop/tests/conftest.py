"""D59 tests: no MuJoCo in any test process; the experiment folder is importable. PYTHONPATH must contain ``src``."""
import json
import os
import sys
from pathlib import Path

sys.modules["mujoco"] = None
os.fsync = lambda fd: None                    # tests write thousands of small files; durability is not under test
HERE = Path(__file__).resolve().parents[1]
for p in (HERE, HERE / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def _remember_pure_functions():
    """Speed only: the cube functions below are pure and are called with the same states thousands of times in these tests."""
    from functools import lru_cache

    import planner_adapter
    from rubiknetic.g5_motion import schedule
    from rubiknetic.perception import facelets, g6_adapter, hypothesis
    one = lru_cache(maxsize=None)(facelets.validate)
    g6_adapter.validate = lambda s: one(s if isinstance(s, str) else "".join(s))
    hypothesis.predict_after = schedule.predict_after = lru_cache(maxsize=None)(hypothesis.predict_after)
    plan = planner_adapter.FrozenPlanner.plan
    memo = {}

    def remembered(self, moves, grasp):
        k = (grasp, " ".join(map(str, moves)))
        if k not in memo:
            memo[k] = json.dumps(plan(self, moves, grasp))
        return json.loads(memo[k])
    planner_adapter.FrozenPlanner.plan = remembered


_remember_pure_functions()
