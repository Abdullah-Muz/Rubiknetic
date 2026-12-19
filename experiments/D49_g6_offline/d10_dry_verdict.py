"""D49 item 3: D10 end-to-end DRY verdict on a SYNTHETIC G6 run folder (UNSCORED; NOT A G6 RESULT).

What it does (no simulation, compile or rendering; FAKE executor only):
  1. builds a G6 trials file from the six committed D10 records (``g6_fake_executor.d10_fixture_trials``: each D10
     six-move plan seen as a G6 solve of its inverse scramble X, draw rule ``inverse_of_g4_draw`` = a FIXTURE kind,
     trial seeds 28145-28150 = the D10 dev seeds, offset 500000; the cube is physically home and recoloured to X),
     with the experiment name ``SYNTHETIC_D10`` so every record path and manifest entry says SYNTHETIC;
  2. runs the G6 runner's real bookkeeping path (``g6_exec.execute``: manifest, STARTS, BEGUN, ledger, records)
     with ``FakeExecutor`` replaying the D10 records; commit / head ids are the literal ``SYNTHETIC-D10-DRY``;
  3. runs the whole verdict stack on the folder: primary verdict (``g6_exec.run_verdict`` = ``g6_integrity`` +
     ``g6_verdict``), independent re-score (``g6_rescore``), field-by-field comparison (``g6_combined``) and the G6
     failure-reason mapping (``g6_reasons``);
  4. writes a SMALL report (JSON) with the verdict, k/N, interval, reasons and agreement; the folder itself is built
     in a scratch directory and is not committed.

Stubs (disclosed in the report): the frozen-path git check is stubbed clean (the synthetic commit id is not a git
commit); code hashes are the real SHA-256 of the D49 files at build time; there are no artifacts (fake executor).

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D49_g6_offline/d10_dry_verdict.py --work SCRATCH_DIR [--report results/FILE.json]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_combined as GC  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_integrity as GI  # noqa: E402

EXP = "SYNTHETIC_D10"
COMMIT = "SYNTHETIC-D10-DRY"
SEEDS = {t: int(t[1:]) for t in F.D10_TIDS}
ENV = {"mujoco": "fake (SYNTHETIC)", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake",
       "threads": {}}
LABEL = ("SYNTHETIC D10 DRY VERDICT (D49, UNSCORED): six committed D10 G4 tours replayed by a FAKE executor as "
         "recoloured G6 'solves' of their inverse scrambles; NOT a G6 run, NOT a G6 result, no simulation")


def build(work: Path) -> tuple[Path, Path, dict]:
    """Synthetic run folder under ``work`` (wiped first). Returns (plans dir, run dir, trials document)."""
    work = Path(work)
    if work.exists():
        shutil.rmtree(work)
    plans, out = work / "plans", work / "run"
    doc, src = F.d10_fixture_trials(plans, SEEDS, 500000, exp=EXP)
    (work / "SYNTHETIC_README.txt").write_text(LABEL + "\n", encoding="utf-8")
    (work / "trials.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
    doc2, info = X.load_g6_trials(doc, base=plans)
    n = X.execute(out, doc2, info, COMMIT, ENV, COMMIT, executor=F.FakeExecutor(src), code=GI.code_hashes(),
                  log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
                  find_workers=lambda o: [], load_retry_sleep_s=0.0)
    assert n == len(SEEDS)
    return plans, out, doc


def dry_verdict(work: Path) -> dict:
    plans, out, doc = build(work)
    v = GC.combined_verdict(out, doc, plans, code=GI.code_hashes(), git=lambda *a: "", check_artifacts=True)
    p, q, c = v["primary"], v["rescore"], v["comparison"]
    a = p["aggregate"]
    man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
    rep = {
        "label": LABEL,
        "synthetic": {"experiment": EXP, "manifest_commit": man.get("commit"), "mode": man.get("mode"),
                      "draw_rule": doc["trials"][0]["draw_rule"], "trial_seeds": sorted(SEEDS.values()),
                      "stubs": ["frozen-path git check stubbed clean (synthetic commit id)",
                                "fake executor replays committed D10 records; no artifacts"]},
        "combined_status": c["combined_status"], "scorers_agree": c["agree"], "disagreements": c["disagreements"],
        "fields_compared": len(c["compared"]), "comparison_notes": c["notes"],
        "primary": {"integrity_status": p["integrity_status"], "integrity_problems": p["integrity_problems"],
                    "status": a["status"], "k": a.get("k_success"), "N": a.get("n_started"),
                    "n_registered": a.get("n_registered"), "solve_success": a.get("solve_success"),
                    "failed_tids": a.get("failed_tids"), "reasons_g4_table": a.get("reasons_g4_table"),
                    "reasons_first_failed_op": a.get("reasons_first_failed_op"),
                    "reasons_g6": p.get("reasons_g6"), "colour_solved": (a.get("recolouring") or {}).get(
                        "colour_solved"), "per_op_all": (a.get("per_op") or {}).get("all_ops"),
                    "final": p["final"], "unresolved": p["unresolved"]},
        "rescore": {"status": q["status"], "problems": q["problems"], "k_in_scope": q.get("k_in_scope"),
                    "N": q.get("n"), "interval_in_scope": q.get("interval_in_scope"),
                    "colour_solved": q.get("colour_solved")},
        "per_trial": {tid: {"d10_source": "s" + tid.split("_")[1], "pass": t.get("pass"),
                            "reason_g6": t.get("reason_g6"), "reason_g4_table": t.get("reason_g4_table"),
                            "failure_ids_primary": t.get("failure_ids"),
                            "failure_ids_rescore": q["trials"][tid].get("failure_ids"),
                            "colour_solved": t.get("colour_solved")} for tid, t in p["trials"].items()},
    }
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 synthetic D10 dry verdict (UNSCORED)")
    ap.add_argument("--work", type=Path, required=True, help="scratch directory for the synthetic folder (wiped)")
    ap.add_argument("--report", type=Path, help="write the small JSON report here")
    a = ap.parse_args(argv)
    rep = dry_verdict(a.work)
    text = json.dumps(rep, indent=1, default=str)
    if a.report:
        a.report.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if rep["combined_status"] == "REPORTED" and rep["scorers_agree"] else 1


if __name__ == "__main__":
    sys.exit(main())
