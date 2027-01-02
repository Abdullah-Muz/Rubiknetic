"""pytest plugin (``-p without_the_planner``): D59's tests without G4's planner. ``planner_adapter.FrozenPlanner`` becomes the small stand-in of ``standin_robot.py`` before anybody imports it.
For times when the real planner may not run. What a test says about the planner's own steps, costs or files then fails or says nothing."""
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import planner_adapter  # noqa: E402
import standin_robot  # noqa: E402

planner_adapter.FrozenPlanner = standin_robot.Planner
