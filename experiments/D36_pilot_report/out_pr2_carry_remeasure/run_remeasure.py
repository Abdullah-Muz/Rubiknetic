"""Re-run the D36 report on the committed PR2 records with section e's carry_slip module loaded from the checkout
that holds the records and plans (the main working tree), so that carry_slip's Path.relative_to(REPO) labels resolve.

Why: experiments/D32_carry_slip/carry_slip.py labels record and plan files with f.relative_to(REPO), REPO being its
own checkout. Run from a worktree against records in the main tree, every record raised ValueError (pr2_pilot_final
section e: n_carries 0, all 10 records in errors). carry_slip.py is in experiments/E9_scored_g4/run.py FROZEN_PATHS,
so it is not edited. Instead this driver pre-loads the main tree's carry_slip.py (byte-identical to this checkout's,
sha256 checked below) into report.py's module cache. No code is changed; nothing is written outside --out-dir.

Usage (WSL): python -B run_remeasure.py <report.py arguments>
"""
import hashlib
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MAIN = Path("/mnt/c/dev/Rubiknetic")
OWN_CS = REPO / "experiments" / "D32_carry_slip" / "carry_slip.py"
MAIN_CS = MAIN / "experiments" / "D32_carry_slip" / "carry_slip.py"
OWN_LEDGER = REPO / "experiments" / "D31_rl_qualification" / "ledger.py"
MAIN_LEDGER = MAIN / "experiments" / "D31_rl_qualification" / "ledger.py"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


for own, main in ((OWN_CS, MAIN_CS), (OWN_LEDGER, MAIN_LEDGER)):
    if sha(own) != sha(main):
        sys.exit(f"{main} differs from {own}: refusing to substitute it")
print(f"carry_slip.py sha256 {sha(MAIN_CS)} (identical in both checkouts); loaded from {MAIN_CS}")

sys.path.insert(0, str(REPO))
report = load("d36_report", REPO / "experiments" / "D36_pilot_report" / "report.py")
cs = load("d36_carry_slip", MAIN_CS)
assert Path(cs.REPO) == MAIN, cs.REPO
report._MODS["carry_slip"] = cs
sys.exit(report.main(sys.argv[1:]))
