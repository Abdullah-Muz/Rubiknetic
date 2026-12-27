"""Practice round 4 (PR4): the reading by the pass rule (P-212 (2) read for this round; DESIGN_ROUND4.md, section 3).  python -B reading.py REPORT TRIALS REJUDGE OUT
In this order:
FAIL         a finished tour has failed (criteria.py says so and the second judge does not say the opposite), WHATEVER ELSE is the case: also if the run broke off, was given up, or something cannot be read
UNDECIDABLE  the judges differ, or a field cannot be read
INCOMPLETE   not all tours were flown. It means "not passed"; it is reported with all its records and is no ground for another round by itself
PASS         complete, all ten tours pass, planned stop and restart PASS, pose check PASS, both judges agree; otherwise FAIL
The rule itself is round 3's program (tools/post_pr3_lib.py, reading), with this round's name. Exit 0 PASS, 1 FAIL, 4 INCOMPLETE, 5 UNDECIDABLE."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import post_pr3_lib as L  # noqa: E402


def reading(report: dict, trials: dict, rejudge: dict) -> dict:
    L.LABEL = "PR4"
    r = L.reading(report, trials, rejudge.get("status", "NOT RUN"))
    r["rule"] = "P-212 (2), read for PR4: complete, 10 of 10 tours pass, planned stop and restart PASS, pose check PASS, both judges agree; no exception"
    second = {k: v.get("verify_g4") for k, v in (rejudge.get("per_tour") or {}).items()}
    try:
        failed = [x["id"] for x in report["a_verdict_criteria"]["per_trial"] if x.get("pass_") is False and second.get(str(x["id"]).split("/")[-1]) is not True]
    except (KeyError, TypeError):
        failed = []
    if failed:
        r["also"], r["undecidable_why"], r["failing_trials"] = [r["mechanical_outcome"], *r["undecidable_why"]], [], failed
        r["mechanical_outcome"] = "FAIL"
        return r
    if r["mechanical_outcome"] == "INCOMPLETE":
        r["failing_trials"] = []
        r["means"] = "not passed; reported with all its records; no ground for another round by itself"
    if rejudge.get("status") != "AGREE" and r["mechanical_outcome"] in ("PASS", "FAIL"):
        r["undecidable_why"], r["mechanical_outcome"] = [*r["undecidable_why"], f"the two judges: {rejudge.get('status')}"], "UNDECIDABLE"
    if len(trials.get("trials") or []) != 10 and r["mechanical_outcome"] == "PASS":
        r["undecidable_why"], r["mechanical_outcome"] = ["not ten tours in the list"], "UNDECIDABLE"
    r["undecidable_why"] = [w.replace("PR3", "PR4") for w in r["undecidable_why"]]
    return r


if __name__ == "__main__":
    a = [json.loads(Path(x).read_bytes()) for x in sys.argv[1:4]]
    r = reading(*a)
    with open(sys.argv[4], "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(r, indent=1) + "\n")
    print(f"READING: {r['mechanical_outcome']}", "" if not r["undecidable_why"] else r["undecidable_why"], "failing:", r["failing_trials"] or "none")
    sys.exit({"PASS": 0, "FAIL": 1, "INCOMPLETE": 4}.get(r["mechanical_outcome"], 5))
