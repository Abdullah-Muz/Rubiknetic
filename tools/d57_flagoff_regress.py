"""D57 dynamic flag-OFF regression: pre-checks before each run and the pre-stated comparison (UNSCORED; NOT RUN).

Used by the disabled queue entries d57_flagoff_pr2 / d57_flagoff_dev / d57_flagoff_compare of
tools/after_pilot_option_tests.conf (branch g4-pr2-rca). The workload and the acceptance rule are those of
experiments/D57_optionA_dev/DECISION_TABLE.md section 1 (branch g4-optionA-dev, revision 1, 0a3d9f4): P-194's bitwise
prefix regression workload, seed 29899 c1, plan d22_tour.json, --stop-after 5, run once on the PR2 checkout of 2276c24
(REF) and once on the option-A branch with OPTA None (NEW). This script never runs MuJoCo; it reads files only.

  precheck --role ref --root R [--manifest M] --out F
      REF: every git-ignored artifact of PR2's MANIFEST.json (not a .py file, not a compiled plan: D57
      flag_off_identity.py's is_artifact rule) has the manifest's sha256 under R, and R's seq_tour.py has PR2's blob
      6d77ad2e... Records the worktree HEAD (read from its gitdir, no git call). Exit 0 PASS, 1 FAIL.
  precheck --role new --root R [--manifest M] --out F
      NEW: R's own experiments/D57_optionA_dev/flag_off_identity.py --root R --manifest M must PASS (its static
      flag-OFF identity, the 448-file blob table and the same artifact rule). Records HEAD. Exit 0 PASS, 1 FAIL.
  compare --dir D [--tag 29899_c1] [--cmp CMP_PREFIX_PY] [--out D/verdict.json]
      D holds precheck_ref.json, precheck_new.json, ref/ and new/. PASS only if all of:
        (1) both pre-checks recorded PASS;
        (2) cmp_prefix NEW->REF and REF->NEW both pass (trace_TAG.npz and signals_TAG.npz; both directions = the same
            row counts and bitwise equal arrays);
        (3) neither tour_TAG.json has a harness_error (DECISION_TABLE revision 1, m1: an error fails, it is not
            compared);
        (4) NEW's tour_TAG.json equals REF's after removing wall_s (compared as canonical JSON text, so NaN equals
            NaN), and NEW has no optA / optA_log key.
      Any difference: FAIL, which refutes the flag-OFF identity claim; no candidate tour may run until the cause is
      found, and the failure is kept as a result. Exit 0 PASS, 1 FAIL, 2 cannot compare (a file missing).
Labels: the verdict is a VALIDATED_RESULT only once run and recorded; until then this is a PROPOSAL.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

MANIFEST = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/MANIFEST.json"   # read only
SEQ_REL = "experiments/D28_g4_planner/seq_tour.py"
IDENT_REL = "experiments/D57_optionA_dev/flag_off_identity.py"
PR2_SEQ_BLOB = "6d77ad2e290c20c1a75303e508ee0dccc396949a"     # seq_tour.py at 2276c24 (D57 flag_off_identity BASE_BLOB)
CMP_DEFAULT = "/mnt/c/dev/Rubiknetic_wt_pr2_code/experiments/D28_g4_planner/cmp_prefix.py"   # the PR2 checkout's tool
TAG = "29899_c1"
DRIVE_ROOT = "/mnt"


def git_blob_id(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def is_artifact(rel: str) -> bool:
    """D57 flag_off_identity.is_artifact: not Python source, not a compiled plan."""
    return not rel.endswith(".py") and "/results/compiled/" not in rel


def check_artifacts(root: Path, manifest: Path) -> dict:
    man = json.loads(manifest.read_text(encoding="utf-8"))
    arts = {a: h for a, h in man["artifacts"].items() if is_artifact(a)}
    bad = []
    for rel, h in sorted(arts.items()):
        p = root / rel
        if not p.is_file():
            bad.append({"file": rel, "why": "missing"})
        elif hashlib.sha256(p.read_bytes()).hexdigest() != h:
            bad.append({"file": rel, "why": "sha256 differs"})
    return {"manifest": str(manifest), "manifest_commit": man.get("commit"), "checked": len(arts), "differ": bad,
            "pass": bool(arts) and not bad}


def _win_to_wsl(g: str, drive_root: str) -> str:
    m = re.match(r"^([A-Za-z]):[/\\](.*)$", g)
    return f"{drive_root}/{m.group(1).lower()}/{m.group(2).replace(chr(92), '/')}" if m else g


def read_head(root: Path, drive_root: str = DRIVE_ROOT) -> dict:
    """HEAD of a worktree without calling git: the ref name and the commit it resolves to (loose ref or packed-refs)."""
    dotgit = root / ".git"
    try:
        if dotgit.is_file():
            g = Path(_win_to_wsl(dotgit.read_text().strip().split("gitdir: ", 1)[1].strip(), drive_root))
        else:
            g = dotgit
        head = (g / "HEAD").read_text().strip()
    except (OSError, IndexError) as e:
        return {"head": None, "commit": None, "error": f"{type(e).__name__}: {e}"}
    if not head.startswith("ref: "):
        return {"head": head, "commit": head}
    ref = head[5:]
    common = g
    if (g / "commondir").is_file():
        common = (g / (g / "commondir").read_text().strip()).resolve()
    commit = None
    for base in (g, common):
        if (base / ref).is_file():
            commit = (base / ref).read_text().strip()
            break
    if commit is None and (common / "packed-refs").is_file():
        for ln in (common / "packed-refs").read_text().splitlines():
            parts = ln.split()
            if len(parts) == 2 and parts[1] == ref:
                commit = parts[0]
    return {"head": head, "commit": commit}


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def precheck(role: str, root: Path, manifest: Path, out: Path) -> int:
    res = {"role": role, "root": str(root), "git": read_head(root)}
    out.parent.mkdir(parents=True, exist_ok=True)
    if role == "ref":
        seq = root / SEQ_REL
        blob = git_blob_id(seq.read_bytes()) if seq.is_file() else None
        res["seq_tour_blob"] = blob
        res["seq_tour_is_pr2"] = blob == PR2_SEQ_BLOB
        res["artifacts"] = check_artifacts(root, manifest)
        res["pass"] = res["seq_tour_is_pr2"] and res["artifacts"]["pass"]
    else:
        ident = root / IDENT_REL
        if not ident.is_file():
            res["identity"] = {"error": f"{ident} missing"}
            res["pass"] = False
        else:
            tmp = out.with_name(out.stem + "_identity.json")
            rc = _load(ident, "d57_flag_off_identity").main(["--root", str(root), "--manifest", str(manifest),
                                                             "--out", str(tmp)])
            res["identity"] = {"exit": rc, "json": str(tmp)}
            res["pass"] = rc == 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print("D57_PRECHECK", role, "PASS" if res["pass"] else "FAIL", json.dumps({"git": res["git"]}))
    return 0 if res["pass"] else 1


def canon(rec: dict) -> str:
    return json.dumps({k: v for k, v in rec.items() if k != "wall_s"}, sort_keys=True, default=float)


def first_diff_keys(a: dict, b: dict) -> list:
    keys = sorted((set(a) | set(b)) - {"wall_s"})
    return [k for k in keys if json.dumps(a.get(k), sort_keys=True, default=float)
            != json.dumps(b.get(k), sort_keys=True, default=float)][:20]


def compare(d: Path, tag: str, cmp_path: Path, out: Path) -> int:
    ref, new = d / "ref", d / "new"
    need = [d / "precheck_ref.json", d / "precheck_new.json", cmp_path] + \
        [x / f"{p}_{tag}.{e}" for x in (ref, new) for p, e in (("trace", "npz"), ("signals", "npz"), ("tour", "json"))]
    missing = [str(p) for p in need if not p.is_file()]
    if missing:
        print("D57_FLAGOFF CANNOT_COMPARE missing:", " ".join(missing))
        return 2
    reasons = []
    pre = {r: json.loads((d / f"precheck_{r}.json").read_text()) for r in ("ref", "new")}
    for r in ("ref", "new"):
        if pre[r].get("pass") is not True:
            reasons.append(f"precheck_{r} did not pass")
    cmpmod = _load(cmp_path, "d57_cmp_prefix")
    cmp_res = {}
    for name, a, b in (("new_vs_ref", new, ref), ("ref_vs_new", ref, new)):
        rows = [cmpmod.cmp(a / f"{p}_{tag}.npz", b / f"{p}_{tag}.npz") for p in ("trace", "signals")]
        ok = all(r["prefix_equal"] for r in rows)
        cmp_res[name] = {"results": rows, "pass": ok}
        print("CMP_PREFIX", json.dumps({"tag": tag, "new": str(a), "ref": str(b), "results": rows, "pass": ok}))
        if not ok:
            reasons.append(f"cmp_prefix {name} failed")
    tr = json.loads((ref / f"tour_{tag}.json").read_text())
    tn = json.loads((new / f"tour_{tag}.json").read_text())
    for name, t in (("ref", tr), ("new", tn)):
        if t.get("harness_error") is not None:
            reasons.append(f"{name} tour has a harness_error")
    opta = sorted(k for k in tn if k in ("optA", "optA_log"))
    if opta:
        reasons.append(f"new tour has key(s) {opta}")
    tour_equal = canon(tr) == canon(tn)
    if not tour_equal:
        reasons.append(f"tour_{tag}.json differs (except wall_s); first differing keys {first_diff_keys(tr, tn)}")
    verdict = "PASS" if not reasons else "FAIL"
    res = {"verdict": verdict, "reasons": reasons, "tag": tag, "dir": str(d), "cmp_prefix_tool": str(cmp_path),
           "cmp_prefix": cmp_res, "tour_equal_except_wall_s": tour_equal,
           "wall_s": {"ref": tr.get("wall_s"), "new": tn.get("wall_s")},
           "handoffs_completed": {"ref": tr.get("handoffs_completed"), "new": tn.get("handoffs_completed")},
           "git": {"ref": pre["ref"].get("git"), "new": pre["new"].get("git")},
           "rule": "experiments/D57_optionA_dev/DECISION_TABLE.md section 1 (g4-optionA-dev 0a3d9f4); "
                   "tools/after_pilot_option_tests.conf d57_* comment"}
    out.write_text(json.dumps(res, indent=1, default=float) + "\n", encoding="utf-8")
    print("D57_FLAGOFF", verdict, json.dumps(reasons))
    return 0 if verdict == "PASS" else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("precheck")
    p.add_argument("--role", choices=("ref", "new"), required=True)
    p.add_argument("--root", required=True)
    p.add_argument("--manifest", default=MANIFEST)
    p.add_argument("--out", required=True)
    c = sub.add_parser("compare")
    c.add_argument("--dir", required=True)
    c.add_argument("--tag", default=TAG)
    c.add_argument("--cmp", default=CMP_DEFAULT)
    c.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "precheck":
        return precheck(a.role, Path(a.root), Path(a.manifest), Path(a.out))
    d = Path(a.dir)
    return compare(d, a.tag, Path(a.cmp), Path(a.out) if a.out else d / "verdict.json")


if __name__ == "__main__":
    sys.exit(main())
