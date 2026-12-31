#!/bin/bash
# D-3: the clone of its own, made by Linux, so that main stays untouched and git works for the runner. After the freeze and the row of the start, when branch g4-d3-run (made from that commit of main) is on GitHub:
#   bash make_clone.sh [TARGET]       default /mnt/c/dev/Rubiknetic_d3_run; it must not exist
{
SRC=${PR4_SRC:-/mnt/c/dev/Rubiknetic}; T=${1:-/mnt/c/dev/Rubiknetic_d3_run}; URL=${PR4_URL:-https://github.com/Abdullah-Muz/Rubiknetic.git}
P=${PR4_P:-/home/fwdev/.venvs/rubiknetic/bin/python}
[ ! -e "$T" ] || { echo "REFUSED: $T exists" >&2; exit 2; }
git clone -q --single-branch --branch g4-d3-run "$URL" "$T" || exit 2
cd "$T" || exit 2
git config core.autocrlf false; git config user.name "$(git --git-dir="$SRC/.git" config user.name)"; git config user.email "$(git --git-dir="$SRC/.git" config user.email)"
# the robot model and the magnet table are not in the repository: copied from main, then checked against the list with their checksums (as pilot_r4/make_clone.sh)
$P -B - "$SRC" <<'PY' || exit 2
import json, shutil, sys
from pathlib import Path
src, n = Path(sys.argv[1]), 0
def names(x):
    if isinstance(x, str) and x.startswith(("third_party_cad/", "experiments/")):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from names(k)
            yield from names(v)
    elif isinstance(x, list):
        for v in x:
            yield from names(v)
for rel in sorted(set(names(json.loads(Path("tools/artifact_bundle_files.json").read_text())))):
    if (src / rel).is_file() and not Path(rel).exists():
        Path(rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / rel, rel)
        n += 1
print(n, "files copied")
PY
$P -B tools/install_artifact_bundle.py --check || exit 2
git status --short
echo "ready: $T at $(git log -1 --format=%h)"
exit 0; }
