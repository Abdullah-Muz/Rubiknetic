"""STAND-IN for ``gaps_aimed.py together`` in the dry run: the same program, but what the measurement rests on is made up instead of read from a MuJoCo model."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gaps_aimed as GA  # noqa: E402

ROBOT = "experiments/D28_g4_planner/seq_tour.py"


def made_up_inputs(repo: Path) -> dict:
    return {"planner_files": {ROBOT: GA.GC.T.sha((repo / ROBOT).read_bytes())}, "files_outside_the_repository": {"number": 1, "sha256_of_all": "6" * 64}, "scene_sha256": "5" * 64, "programs": GA.GC.programs(),
            "aim_numbers_sha256": GA.GC.judges_angles().REGISTERED, "versions": {"mujoco": "made up"}}


if __name__ == "__main__":
    GA.inputs_here = made_up_inputs
    sys.exit(GA.main())
