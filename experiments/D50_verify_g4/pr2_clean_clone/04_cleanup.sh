#!/usr/bin/env bash
# Step 3: delete the clone and its detached worktree (scratch only).
set -euo pipefail
S=<SCRATCH>
cd "$S"
[ "$(pwd)" = "$S" ] || exit 1
date -u +"start %Y-%m-%dT%H:%M:%SZ" > g7_log/04_cleanup.txt
rm -rf "$S/g7_d36wt"
rm -rf "$S/g7_clean"
for d in g7_d36wt g7_clean; do test ! -e "$S/$d" && echo "$d deleted" >> g7_log/04_cleanup.txt; done
date -u +"end %Y-%m-%dT%H:%M:%SZ" >> g7_log/04_cleanup.txt
cat g7_log/04_cleanup.txt
