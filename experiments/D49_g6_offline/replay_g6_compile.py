"""Starts G6's compile programs under a name that the project's other programs look for. Nothing is replayed (UNSCORED).

  python -B replay_g6_compile.py one|run_b|long <arguments of g6_compile_one.py, g6_run_b.py or g6_compile_long.py>

Why: the launchers of G4 and D62 find other runs by MuJoCo in the memory map or by the program's name (``replay*.py``, ``run.py``, ...). The guarded process hides its memory map, so a compile in the guard was
invisible to them. This process lives as long as the run and has such a name."""
import runpy
import sys
from pathlib import Path

PROGRAMS = {"one": "g6_compile_one.py", "run_b": "g6_run_b.py", "long": "g6_compile_long.py"}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in PROGRAMS:
        sys.exit(__doc__)
    sys.argv[:] = [str(Path(__file__).resolve().parent / PROGRAMS[sys.argv[1]]), *sys.argv[2:]]
    runpy.run_path(sys.argv[0], run_name="__main__")
