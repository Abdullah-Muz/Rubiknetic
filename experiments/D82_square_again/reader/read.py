"""Door for D78's launcher: starts ../read2.py."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
runpy.run_path(str(Path(__file__).resolve().parents[1] / "read2.py"), run_name="__main__")
