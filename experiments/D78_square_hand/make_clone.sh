#!/bin/bash
# D78: a run clone of its own, made by Linux, so that main and every other checkout stay untouched. After the row is on main and the branch g4-square-run (made from that commit of main) is on GitHub:
#   bash make_clone.sh [TARGET]       default /mnt/c/dev/Rubiknetic_square_run; it must not exist. Copies about 2.5 GB: not while another flight runs
{
SRC=${D78_SRC:-/mnt/c/dev/Rubiknetic}; T=${1:-/mnt/c/dev/Rubiknetic_square_run}; URL=${D78_URL:-https://github.com/Abdullah-Muz/Rubiknetic.git}
P=/home/fwdev/.venvs/rubiknetic/bin/python
[ ! -e "$T" ] || { echo "REFUSED: $T exists" >&2; exit 2; }
git clone -q --single-branch --branch g4-square-run "$URL" "$T" || exit 2
cd "$T" || exit 2
git config core.autocrlf false
# the robot model and the magnet table are not in the repository: the files of round 4's own list, copied and then checked against its checksums
$P -B - "$SRC" <<'PY' || exit 2
import hashlib, json, shutil, sys
from pathlib import Path
src, man, n, bad = Path(sys.argv[1]), json.loads(Path("experiments/E9_scored_g4/pilot_r4/run/results/MANIFEST.json").read_bytes()), 0, []
for rel, h in man["artifacts"].items():
    if not Path(rel).exists() and (src / rel).is_file():
        Path(rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / rel, rel)
        n += 1
    if not Path(rel).is_file() or hashlib.sha256(Path(rel).read_bytes()).hexdigest() != h:
        bad.append(rel)
print(n, "files copied;", len(bad), "not as in round 4's list", *bad[:5])
sys.exit(2 if bad else 0)
PY
git status --short
echo "ready: $T at $(git log -1 --format=%h)"
exit 0; }
