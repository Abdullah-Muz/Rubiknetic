"""D57 static flag-OFF identity check (UNSCORED; offline; no MuJoCo, no git call).

Claim checked: with seq_tour.OPTA = None (its only module value) the executor is the PR2 controller byte for byte,
apart from inserted statements that cannot run.
  1. seq_tour.py: `OPTA = None` is assigned exactly once, at module level, and nowhere else (no other store, no
     `global OPTA`, no `del`). Every other use of the name is inside a guard: an `if OPTA is not None:` statement
     with no `else`, occupying whole lines.
  2. Guards cannot change the OFF path: no yield / await (would turn a function into a generator or coroutine), no
     global / nonlocal; every name a guard stores is already a local of its enclosing function outside the guards
     (a new store would make that name local everywhere in the function: Python scoping), so no name moves between
     local and global scope. Not claimed (corrected in revision 1, review section 1 / m1): an unchanged name table. A
     guard's reference to an enclosing local can make it a cell variable and add free variables to nested functions
     (a_receive's k; r1, b_receive, do_turn); values and floating-point arithmetic are the same, and line numbers
     after the first insertion shift (a traceback text would differ).
  3. Removing the whole-line spans of the guards and of the `OPTA = None` line gives bytes whose git blob id is the
     PR2 controller's seq_tour.py blob (6d77ad2e..., D51 py_blobs_2276c24.tsv).
  4. Every other file of D51's 2276c24 blob table (448 .py files: controller, compiler, planner, cube physics and
     logic, tests) has its PR2 blob id in this worktree (no file of the table modified or missing).
  5. Optional (--manifest, revision 1, review m12; D41 artifact_check's rule): every git-ignored artifact the
     manifest lists (anything that is not a .py file and not a compiled plan: robot model, gripper calibration,
     meshes, magnet tables, D8 checks) has the manifest's sha256 in this worktree. A missing or different file fails.
     The launcher passes the PR2 manifest (read only).
Output: JSON with every guard (line, enclosing function, hook called) and the verdict; exit 0 only on PASS.
Usage: python -B flag_off_identity.py [--root REPO] [--manifest MANIFEST.json] [--out FILE]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SEQ_REL = "experiments/D28_g4_planner/seq_tour.py"
TABLE_REL = "experiments/D51_pr2_rca/py_blobs_2276c24.tsv"
BASE_BLOB = "6d77ad2e290c20c1a75303e508ee0dccc396949a"     # seq_tour.py at 2276c24 (PR2) = at d028661b
FLAG = "OPTA"


def git_blob_id(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def is_guard(n) -> bool:
    t = getattr(n, "test", None)
    return (isinstance(n, ast.If) and isinstance(t, ast.Compare) and isinstance(t.left, ast.Name)
            and t.left.id == FLAG and len(t.ops) == 1 and isinstance(t.ops[0], ast.IsNot)
            and isinstance(t.comparators[0], ast.Constant) and t.comparators[0].value is None)


def _parents(tree):
    par = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            par[c] = n
    return par


def _stores(nodes, skip_guards: bool) -> set:
    """Names stored (assigned, augmented, for/with/except targets, imports) in nodes, not descending into nested
    function / class / lambda / comprehension scopes; with skip_guards, not descending into guards either."""
    out = set()
    stack = list(nodes)
    while stack:
        n = stack.pop()
        if skip_guards and is_guard(n):
            continue
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
            continue
        if isinstance(n, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            continue
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in n.names)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            out.add(n.name)
        stack.extend(ast.iter_child_nodes(n))
    return out


def check_source(src: str, base_blob: str = BASE_BLOB) -> dict:
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    par = _parents(tree)
    problems, guards, spans = [], [], []
    assigns = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
               and isinstance(n.targets[0], ast.Name) and n.targets[0].id == FLAG]
    if len(assigns) != 1 or not (isinstance(assigns[0].value, ast.Constant) and assigns[0].value.value is None):
        problems.append("module must assign OPTA = None exactly once")
    for a in assigns:
        spans.append((a.lineno, a.end_lineno))
    guard_nodes = [n for n in ast.walk(tree) if is_guard(n)]
    inside = set()
    for g in guard_nodes:
        for n in ast.walk(g):
            inside.add(n)
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id == FLAG and n not in inside and not any(n is a.targets[0] for a in assigns):
            problems.append(f"line {n.lineno}: OPTA used outside a guard")
        if isinstance(n, (ast.Global, ast.Nonlocal)) and FLAG in n.names:
            problems.append(f"line {n.lineno}: global/nonlocal OPTA")
        if isinstance(n, ast.Delete) and any(isinstance(t, ast.Name) and t.id == FLAG for t in n.targets):
            problems.append(f"line {n.lineno}: del OPTA")
    for g in guard_nodes:
        if any(is_guard(p) for p in _ancestors(g, par)):
            continue                                   # nested guard: covered by the outer one
        if g.orelse:
            problems.append(f"line {g.lineno}: guard has an else branch")
        for n in ast.walk(g):
            if isinstance(n, (ast.Yield, ast.YieldFrom, ast.Await, ast.Global, ast.Nonlocal)):
                problems.append(f"line {g.lineno}: {type(n).__name__} inside a guard")
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id == FLAG:
                problems.append(f"line {g.lineno}: OPTA stored inside a guard")
        fn = next((p for p in _ancestors(g, par) if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
        if fn is None:
            problems.append(f"line {g.lineno}: guard at module level")
        else:
            a = fn.args
            local = {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs} | \
                    ({a.vararg.arg} if a.vararg else set()) | ({a.kwarg.arg} if a.kwarg else set())
            local |= _stores(fn.body, skip_guards=True)
            new = _stores(g.body, skip_guards=False) - local
            if new:
                problems.append(f"line {g.lineno}: guard stores new local name(s) {sorted(new)} in {fn.name}")
        first, last = lines[g.lineno - 1], lines[g.end_lineno - 1]
        if first[:g.col_offset].strip():
            problems.append(f"line {g.lineno}: guard does not start its line")
        rest = last[g.end_col_offset:].strip()
        if rest and not rest.startswith("#"):
            problems.append(f"line {g.end_lineno}: code after the guard on its last line")
        calls = sorted({c.func.attr for c in ast.walk(g) if isinstance(c, ast.Call)
                        and isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name)
                        and c.func.value.id == FLAG})
        guards.append({"line": g.lineno, "end_line": g.end_lineno, "function": fn.name if fn else None,
                       "hooks": calls})
        spans.append((g.lineno, g.end_lineno))
    drop = set()
    for lo, hi in spans:
        drop.update(range(lo, hi + 1))
    rebuilt = "".join(l_ for i, l_ in enumerate(lines, 1) if i not in drop).encode("utf-8")
    blob = git_blob_id(rebuilt)
    if blob != base_blob:
        problems.append(f"source without the OPTA lines has blob {blob}, expected {base_blob}")
    return {"guards": guards, "n_guards": len(guards), "lines_removed": len(drop), "rebuilt_blob": blob,
            "base_blob": base_blob, "problems": problems, "pass": not problems}


def _ancestors(n, par):
    while n in par:
        n = par[n]
        yield n


def check_table(root: Path) -> dict:
    rows = [ln.split("\t") for ln in (root / TABLE_REL).read_text(encoding="utf-8").splitlines() if ln.strip()]
    bad = []
    for blob, rel in rows:
        if rel == SEQ_REL:
            continue
        p = root / rel
        if not p.is_file():
            bad.append({"file": rel, "why": "missing"})
        elif git_blob_id(p.read_bytes()) != blob:
            bad.append({"file": rel, "why": "blob differs"})
    return {"files": len(rows), "checked": len(rows) - 1, "differ": bad, "pass": not bad}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_artifact(rel: str) -> bool:
    """A manifest entry this check hashes: not Python source, not a compiled plan (plans differ per pilot)."""
    return not rel.endswith(".py") and "/results/compiled/" not in rel


def check_artifacts(root: Path, manifest: Path) -> dict:
    man = json.loads(Path(manifest).read_text(encoding="utf-8"))
    arts = {a: h for a, h in man["artifacts"].items() if is_artifact(a)}
    bad = []
    for rel, h in sorted(arts.items()):
        p = root / rel
        if not p.is_file():
            bad.append({"file": rel, "why": "missing"})
        elif sha256(p) != h:
            bad.append({"file": rel, "why": "sha256 differs"})
    return {"manifest": str(manifest), "manifest_commit": man.get("commit"), "checked": len(arts), "differ": bad,
            "pass": bool(arts) and not bad}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(REPO))
    ap.add_argument("--manifest", default=None, help="a pilot MANIFEST.json (read only): artifact sha256 check")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    root = Path(a.root)
    seq_bytes = (root / SEQ_REL).read_bytes()
    if b"\r\n" in seq_bytes:
        print("FLAG_OFF_IDENTITY FAIL: CRLF line endings in seq_tour.py")
        return 1
    res = {"seq_tour": check_source(seq_bytes.decode("utf-8")), "table": check_table(root),
           "seq_tour_blob_now": git_blob_id(seq_bytes)}
    res["pass"] = res["seq_tour"]["pass"] and res["table"]["pass"]
    if a.manifest:
        res["artifacts"] = check_artifacts(root, Path(a.manifest))
        res["pass"] = res["pass"] and res["artifacts"]["pass"]
    txt = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(txt + "\n", encoding="utf-8")
    print(txt)
    print("FLAG_OFF_IDENTITY", "PASS" if res["pass"] else "FAIL")
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
