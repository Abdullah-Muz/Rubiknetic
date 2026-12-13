"""Cross-check: the executor's C2c (seq_tour.a7d_window_decision, sample-by-sample as on_sample runs it) against D43's
offline C2c (evaluate.decide 'three+slope', S = 2.5) on every cached release. Read-only."""
import sys, importlib.util, numpy as np
sys.path.insert(0, "/mnt/c/dev/Rubiknetic/experiments/D43_a7d_options")
import io, contextlib
import common as C
with contextlib.redirect_stdout(io.StringIO()):
    import evaluate as E
src = sys.argv[1] if len(sys.argv) > 1 else "/mnt/c/dev/Rubiknetic_wt_prereview/experiments/D28_g4_planner/seq_tour.py"
import ast
tree = ast.parse(open(src).read())
keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == "a7d_window_decision") or
        (isinstance(n, ast.Assign) and any(isinstance(t, ast.Tuple) and any(getattr(e, "id", "").startswith("A7D_")
         for e in t.elts) for t in n.targets))]
ns = {"np": np}; exec(compile(ast.Module(body=keep, type_ignores=[]), src, "exec"), ns)
dec_fn, WIN, HOR = ns["a7d_window_decision"], ns["A7D_WIN_S"], ns["A7D_HORIZON_S"]

def executor_like(r, ts):
    if ts is None: return "none", None, 0
    t, fz = r["t"], r["fz"]
    win_t0, buf_t, buf_f, n = ts, [], [], 0
    for k in np.flatnonzero(t >= ts - 1e-12):
        tk = float(t[k])
        if tk < win_t0 + WIN - 1e-9:
            buf_t.append(tk); buf_f.append(float(fz[k]))
        else:
            d, m, s = dec_fn(buf_t, buf_f); n += 1
            if d == "recheck" and tk >= ts + HOR - 1e-9: d = "drop"
            if d == "recheck":
                win_t0, buf_t, buf_f = tk, [], []
            else:
                return d, tk, n
    return "none", None, n

rows = E.rows
agree = dis = 0; out = []
for r in rows:
    ts = E.start_aperture(r)
    a = executor_like(r, ts)
    b = E.decide(r, ts, "three+slope", 2.5)
    same = (a[0] == b[0]) or (a[0] == "none" and b[0] == "none")
    agree += same; dis += (not same)
    if not same or r.get("kind") in ("drop",) or a[2] > 1:
        out.append((r["src"], r["kind"], r["rec"], r["ph"], a, b[:2], b[3]))
print("rows", len(rows), "agree", agree, "disagree", dis)
for o in out[:40]: print(o)
