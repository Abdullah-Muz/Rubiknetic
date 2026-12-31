#!/bin/bash
# Practice round 4 (PR4): the round's own clone, made by Linux, so that main stays untouched and git works for the runner. Run from any checkout that has this file:
#   bash make_clone.sh [TARGET]       default /mnt/c/dev/Rubiknetic_pr4_run; it must not exist
{
SRC=${PR4_SRC:-/mnt/c/dev/Rubiknetic}; T=${1:-/mnt/c/dev/Rubiknetic_pr4_run}; URL=${PR4_URL:-https://github.com/Abdullah-Muz/Rubiknetic.git}
P=${PR4_P:-/home/fwdev/.venvs/rubiknetic/bin/python}
[ ! -e "$T" ] || { echo "REFUSED: $T exists" >&2; exit 2; }
git clone -q --single-branch --branch g4-round4-kit "$URL" "$T" || exit 2
cd "$T" || exit 2
git config core.autocrlf false; git config user.name "$(git --git-dir="$SRC/.git" config user.name)"; git config user.email "$(git --git-dir="$SRC/.git" config user.email)"
# the robot model and the magnet table are not in the repository: copied from main, then checked against the list with their checksums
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
