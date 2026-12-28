# Sourced by the programs of practice round 4. The place is the clone this file lies in, never main (DESIGN_ROUND4.md, section 8).
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
REPO=$(cd "$HERE/../../.." && pwd -P)
D=experiments/E9_scored_g4/pilot_r4
PLANS=experiments/D28_g4_planner/results/compiled/pilot_r4
BRANCH=g4-round4-kit
G="git --no-optional-locks"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$REPO/src
if [ "${PR4_TEST:-0}" = 1 ]; then
  P=${PR4_P:?PR4_P is required in a test}; PSCMD=${PR4_PS:-true}; MEMINFO=${PR4_MEMINFO:-/proc/meminfo}
else
  P=/home/fwdev/.venvs/rubiknetic/bin/python; PSCMD="ps -eo pid,ppid,args"; MEMINFO=/proc/meminfo
fi
die() { echo "REFUSED: $*" >&2; exit 2; }
free_gb() { awk '/^MemAvailable:/ {printf "%.2f", $2 / 1048576}' "$MEMINFO"; }
right_place() {
  cd "$REPO" || die "cannot go to $REPO"
  case "$(echo "$REPO" | tr '[:upper:]' '[:lower:]')" in /mnt/c/dev/rubiknetic|*onedrive*) die "this is main or OneDrive; the round runs from its own clone (RUN_CARD.md, step 1)";; esac
  [ "$($G rev-parse --show-toplevel 2> /dev/null)" = "$REPO" ] || die "git does not work here under Linux (a worktree made by Windows?); the round needs its own clone (RUN_CARD.md, step 1)"
  [ "$($G rev-parse --abbrev-ref HEAD)" = "$BRANCH" ] || die "the clone is not on $BRANCH"
  [ -z "$($G status --porcelain --untracked-files=no)" ] || die "files of the clone differ from the commit: $($G status --porcelain --untracked-files=no | head -5)"
}
pushed() { $G merge-base --is-ancestor HEAD "origin/$BRANCH" 2> /dev/null || die "this commit is not on GitHub yet (push it, then: git fetch origin)"; }
model_there() { $P -B tools/install_artifact_bundle.py --check > /dev/null || die "the robot's model files are missing or differ (RUN_CARD.md, step 1)"; }
committed() { local f; for f in "$@"; do $G ls-files --error-unmatch "$f" > /dev/null 2>&1 || die "$f is not committed"; done; }
of_this_project() {                                   # reads ps lines; leaves out those of the user's other work: neither the command nor the folder it runs in belongs to this project
  local l p w
  while read -r l; do
    p=$(echo "$l" | awk '{print $1}'); w=$(readlink "/proc/$p/cwd" 2> /dev/null)
    case "$(echo "$l $w" | tr '[:upper:]' '[:lower:]')" in *rubiknetic*|*pr4*) echo "$l";; *) [ -n "$w" ] || echo "$l";; esac
  done
}
alone() {                                              # not others: what called this one, and unit tests
  local l o p=$$ up=" "
  while [ "${p:-0}" -gt 1 ]; do up="$up$p "; p=$(awk '/^PPid:/ {print $2}' "/proc/$p/status" 2> /dev/null); done
  l=$($PSCMD)                                         # the list first, by itself: the shells of the line below carry this script's own name and would be taken for a second run
  o=$(echo "$l" | RE='(^|[ /])(seq_tour[.]py|replay[A-Za-z0-9_]*[.]py|after_pilot_queue|E9_scored_g4/run[.]py|compile_batch[.]py|plan_provenance[.]py|selfcheck[.]py|run_pilot[.]sh|run_smoke[.]sh|compile_plans[.]sh|D45_drop_injection|make_tour_gif|proof_run_a[.]py|gaps_aimed[.]py|gap_check[.]py|aim3?_launch)' \
    awk -v me=$$ -v up="$up" 'NR > 1 && $2 != me && !index(up, " " $1 " ") && $0 !~ /pytest/ && $0 ~ ENVIRON["RE"]' | of_this_project)
  [ -z "$o" ] || die "another simulation of this project is running (one at a time):
$o"
}
