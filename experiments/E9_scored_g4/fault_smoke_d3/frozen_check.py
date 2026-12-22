"""D-3 launcher frozen-path check, option B (PROPOSAL; awaiting the user's choice between options A and B, README.md
"Frozen-path check: options A and B"). Standard library only: no MuJoCo, no import of run.py or of any experiment module.

Option A (the check before this file existed): refuse when ANY of the 82 G4 `run.FROZEN_PATHS` differs between the
round-2 launch commit and HEAD. It refuses D-3 once `g4-freeze-prep` (7 scoring/documentation frozen files) is merged.

Option B (this file): P-199 (2) "any change under the frozen controller paths voids the round-2 pilot"; "only scoring,
report and documentation changes may follow without a new pilot". Each frozen path that differs is put in one class:
  * controller  -> REFUSED (P-199 (2): the round-2 pilot would no longer be the pilot of record; user's decision);
  * allowed     -> listed on a "note:" line and accepted (ALLOWED_TO_DIFFER: the explicit scoring/report/documentation
                   list below; every entry is a frozen path and none is a controller path, tests check both);
  * other       -> REFUSED (a frozen path that is neither a controller path nor on the allowed list, e.g.
                   integrity.py or compile.py: the launcher does not guess; adding one to ALLOWED_TO_DIFFER is a
                   reviewed edit of this file).
Controller paths: `tools/post_pilot_check.py` CONTROLLER_PATHS (the list of docs/G4_POST_PILOT_RUNBOOK.md step 7, the
zero-diff rule's list; a test checks the two agree), loaded from source, not copied. Since 2026-12-19 (PROPOSAL) it has
41 entries: the 16 of brief #14 plus the 25 frozen files layout.py loads in the simulation worker (D17 hold.py and the
rest of its chain), found by tools/sim_import_graph.py; tools/test_sim_import_graph.py fails if a frozen file reachable
from seq_tour.py is missing from it. run.py also runs in the worker (the harness, not a controller) and stays on
ALLOWED_TO_DIFFER (open item O-9; README "Frozen-path check").

Read-only git: `git --no-optional-locks -C <repo> diff --name-only <base> <head> -- <frozen paths>`.

Usage (WSL, repo root):
  python3 -B experiments/E9_scored_g4/fault_smoke_d3/frozen_check.py --base <pilot-of-record launch commit> [--head HEAD]
Exit codes: 0 accepted (no controller or other frozen difference), 1 refused, 2 error (git, sources).
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import ast  # noqa: E402
import importlib.util  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
RUN_PY = "experiments/E9_scored_g4/run.py"
POST_PILOT_CHECK = "tools/post_pilot_check.py"

# Scoring, report and documentation frozen paths allowed to differ from the round-2 launch commit (PROPOSAL; P-199 (2)
# class). The first seven are the frozen files `g4-freeze-prep` changes (FACT, `git diff --name-only 2276c24
# g4-freeze-prep -- <FROZEN_PATHS>`, 2026-12-19; classes from experiments/E9_scored_g4/POST_PR2_MERGE_PLAN.md
# section 3, branch g4-postpilot-prep). scored_list.py may change again under P-200 (2) (min_free_mem_gb from the PR2
# peak RSS, a scoring change). The preregistration draft is documentation that revision 3 may update before D-3.
ALLOWED_TO_DIFFER = (
    "experiments/E9_scored_g4/verdict.py",          # scoring (verdict): --run-stopped (P-192 NR1 a; candidate D-4)
    "experiments/E9_scored_g4/criteria.py",         # scoring (criteria): comment only in g4-freeze-prep
    "experiments/E9_scored_g4/scored_list.py",      # scoring (scored-list config): min_free_mem_gb (P-193; P-200 (2))
    "experiments/E9_scored_g4/run.py",              # runner: module docstring only in g4-freeze-prep (see README)
    "experiments/E9_scored_g4/plan_provenance.py",  # freeze tool: module docstring only in g4-freeze-prep
    "tests/test_g4_verdict.py",                     # tests of the verdict change
    "tests/test_g4_scored_list.py",                 # tests of the scored-list change
    "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md",   # documentation (revision 3 text)
)


def frozen_paths(repo: Path) -> list[str]:
    """run.py FROZEN_PATHS, parsed with ast (run.py is not imported)."""
    tree = ast.parse((repo / RUN_PY).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "FROZEN_PATHS" for t in node.targets):
            return list(ast.literal_eval(node.value))
    raise ValueError(f"no FROZEN_PATHS assignment in {RUN_PY}")


def controller_paths(repo: Path) -> tuple[str, ...]:
    """tools/post_pilot_check.py CONTROLLER_PATHS (stdlib-only module; loaded from source)."""
    spec = importlib.util.spec_from_file_location("_d3_post_pilot_check", repo / POST_PILOT_CHECK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return tuple(mod.CONTROLLER_PATHS)


def under(path: str, entries) -> bool:
    """True if path is one of entries or lies under a directory entry."""
    return any(path == e or path.startswith(e.rstrip("/") + "/") for e in entries)


def classify(changed, controller, allowed) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"controller": [], "allowed": [], "other": []}
    for f in changed:
        if under(f, controller):
            out["controller"].append(f)
        elif f in allowed:
            out["allowed"].append(f)
        else:
            out["other"].append(f)
    return out


def list_problems(frozen, controller, allowed) -> list[str]:
    """Consistency of the three lists: allowed and controller entries are frozen paths; the two are disjoint."""
    p = [f"controller path not in FROZEN_PATHS: {c}" for c in controller if not under(c, frozen)]
    p += [f"allowed path not in FROZEN_PATHS: {a}" for a in allowed if not under(a, frozen)]
    p += [f"allowed path is a controller path: {a}" for a in allowed if under(a, controller)]
    return p


def changed_frozen(repo: Path, base: str, head: str, frozen) -> list[str]:
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "diff", "--name-only", base, head, "--",
                        *frozen], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"git diff {base} {head} failed: {r.stderr.strip()}")
    return [x for x in r.stdout.splitlines() if x.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", required=True, help="launch commit of the pilot of record (pilot_r<N>/logs/"
                                                  "HEAD_at_launch.txt head line; PR3 under P-212 (6))")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--repo", default=str(REPO))
    a = ap.parse_args(argv)
    repo = Path(a.repo)
    try:
        frozen = frozen_paths(repo)
        controller = controller_paths(repo)
        probs = list_problems(frozen, controller, ALLOWED_TO_DIFFER)
        if probs:
            raise ValueError("; ".join(probs))
        cls = classify(changed_frozen(repo, a.base, a.head, frozen), controller, ALLOWED_TO_DIFFER)
    except Exception as e:  # noqa: BLE001 -- any source or git problem is an error exit, never an acceptance
        print(f"frozen_check: ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print(f"frozen_check (option B): {len(frozen)} frozen paths, {len(controller)} controller entries, "
          f"base {a.base[:12]}, head {a.head}")
    for f in cls["allowed"]:
        print(f"note: frozen path differs, on the allowed scoring/report/documentation list: {f}")
    bad = False
    if cls["controller"]:
        bad = True
        print("REFUSED: frozen CONTROLLER paths differ from the pilot-of-record launch commit (P-199 (2), "
              "P-210 (2): the pilot "
              "would no longer be the pilot of record; user's decision):\n  " + "\n  ".join(cls["controller"]),
              file=sys.stderr)
    if cls["other"]:
        bad = True
        print("REFUSED: frozen paths differ that are neither controller paths nor on ALLOWED_TO_DIFFER "
              "(frozen_check.py; classifying them is the user's decision):\n  " + "\n  ".join(cls["other"]),
              file=sys.stderr)
    if not bad:
        print(f"accepted: no controller or unlisted frozen path differs ({len(cls['allowed'])} allowed differences)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
