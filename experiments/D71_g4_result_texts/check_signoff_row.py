"""D71: do G6's three readers accept the sign-off row of G4? Read-only.   python -B check_signoff_row.py G6_TREE

G6_TREE: a checkout of branch g6-robot-update, as it is or with patches/0005_g4_signoff_words_p303.patch applied. Each reader gets a small made-up log that
ends with the row of 2026-12-24 or with the row of SIGNOFF_ROW_R4.md (a made-up number and date; the real freeze commit). Nothing of G6 is changed."""
import importlib
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE, TREE = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
PAGE = (HERE / "SIGNOFF_ROW_R4.md").read_text(encoding="utf-8")
OLD_PAGE = (HERE.parents[1] / "experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md").read_text(encoding="utf-8")
COMMIT = re.search(r"The freeze commit is `([0-9a-f]{40})`", PAGE)[1]


def filled(page: str) -> str:
    (row,) = re.findall(r"^\| P-NNN \| \*\*G4 signed off;.*\|$", page, re.M)
    return row.replace("P-NNN", "P-900").replace("FULL-40-CHARACTER-COMMIT", COMMIT).replace("yyyy-mm-dd", "2027-01-31")


ROWS = {"the row of 2026-12-24": filled(OLD_PAGE), "the row of SIGNOFF_ROW_R4.md": filled(PAGE)}
RECORD = re.search(r"^\| P-NNN\+1 \|.*\|$", PAGE, re.M)[0].replace("P-NNN+1", "P-901").replace("P-NNN", "P-900")
RECORD = re.sub(r"\{\{\w+\}\}", "0 of 0", RECORD)                                     # made-up values for the places to fill
LOGS = {**ROWS, "the new row, with the record row behind it": f"{ROWS['the row of SIGNOFF_ROW_R4.md']}\n{RECORD}", "the new row with one word added": ROWS["the row of SIGNOFF_ROW_R4.md"].replace("PASS in", "PASS now in"),
        "the row for NOT PASSED": re.search(r"^\| P-NNN \| \*\*G4 NOT PASSED.*\|$", PAGE, re.M)[0].replace("P-NNN", "P-900")}
sys.path[:0] = [str(TREE / "src"), str(TREE / "experiments/D53_g6_s1_tools"), str(TREE / "experiments/D49_g6_offline")]
F = importlib.import_module("rubiknetic.g6.g4_freeze")
C = importlib.import_module("d53_common")
RULE = re.search(r"^AGREED=.*?^signoff_of\(\) \{.*?^\}$", (TREE / "experiments/D49_g6_offline/s1_compile.sh").read_text(encoding="utf-8"), re.M | re.S)[0]


def launcher(log: str) -> bool:
    r = subprocess.run(["bash", "-c", RULE + "\nsignoff_of"], input=log.encode(), capture_output=True, timeout=60)
    if r.stderr:
        print("   ", r.stderr.decode().strip()[:300])
    return bool(r.stdout.strip())


print(f"tree: {TREE}\nmodule: {F.__file__}")
for name, log in LOGS.items():
    log = f"| P-899 | **Something else** | RECORDED |\n{log}\n"
    got = {"freeze pin (g4_freeze.signoff_problems)": not F.signoff_problems(log, "G4", "P-900", COMMIT), "list builder (d53_common.signed_off)": C.signed_off([("log", log)], "G4"), "launcher (s1_compile.sh signoff_of)": launcher(log)}
    print(f"{name}: " + "; ".join(f"{k}: {'ACCEPTS' if x else 'refuses'}" for k, x in got.items()))
