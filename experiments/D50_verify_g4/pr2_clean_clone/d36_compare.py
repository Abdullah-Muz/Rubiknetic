#!/usr/bin/env python3
"""Compare a reproduced D36 report JSON with the committed one, section by section, ignoring timestamps, absolute
paths and runtimes. Read-only; prints to stdout.

Normalisation: every string has the known repository roots replaced by <REPO>/ (and a D36 output folder name by
<OUT>/); keys named generated_utc, runtime_s, *_runtime_s, peak_rss_mb, tb and traceback are dropped; a section-f
string of the form "(<n> s)" is masked. Lists and dicts are compared recursively; the first differences per section
are printed with their JSON path.

Usage: python -B d36_compare.py COMMITTED.json REPRODUCED.json ROOT [ROOT ...]
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import re  # noqa: E402

DROP = {"generated_utc", "runtime_s", "peak_rss_mb", "tb", "traceback", "runtime_s_ledger"}


def norm(x, roots):
    if isinstance(x, dict):
        return {k: norm(v, roots) for k, v in x.items() if k not in DROP and not k.endswith("_runtime_s")}
    if isinstance(x, list):
        return [norm(v, roots) for v in x]
    if isinstance(x, str):
        for r in roots:
            x = x.replace(r.rstrip("/") + "/", "<REPO>/").replace(r.rstrip("/"), "<REPO>")
        x = re.sub(r"experiments/D36_pilot_report/(out_[A-Za-z0-9_]+|results)/", "experiments/D36_pilot_report/<OUT>/",
                   x)
        x = re.sub(r"\(\d+(\.\d+)? s\)", "(<t> s)", x)
        return x
    return x


def diff(a, b, path, out, cap=20):
    if len(out) >= cap:
        return
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        out.append(f"{path}: type {type(a).__name__} vs {type(b).__name__}")
        return
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"{path}.{k}: only in reproduced")
            elif k not in b:
                out.append(f"{path}.{k}: only in committed")
            else:
                diff(a[k], b[k], f"{path}.{k}", out, cap)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f"{path}: list length {len(a)} vs {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}[{i}]", out, cap)
    elif a != b:
        out.append(f"{path}: {str(a)[:160]!r} vs {str(b)[:160]!r}")


def main() -> int:
    com = json.load(open(sys.argv[1], encoding="utf-8"))
    rep = json.load(open(sys.argv[2], encoding="utf-8"))
    roots = sorted(sys.argv[3:], key=len, reverse=True)
    c, r = norm(com, roots), norm(rep, roots)
    keys = [k for k in com if not k.endswith("_runtime_s")]
    print(f"top-level keys committed {len(com)}, reproduced {len(rep)}; same set: {set(com) == set(rep)}")
    n_equal = 0
    for k in keys:
        if k not in r:
            print(f"[MISSING] {k}: absent in the reproduced report")
            continue
        d: list[str] = []
        diff(c[k], r[k], k, d)
        if not d:
            n_equal += 1
            print(f"[EQUAL] {k}")
        else:
            print(f"[DIFF]  {k}: {len(d)}{'+' if len(d) >= 20 else ''} difference(s)")
            for x in d:
                print(f"          {x}")
    print(f"{n_equal} of {len(keys)} top-level entries equal after normalisation")
    return 0


if __name__ == "__main__":
    sys.exit(main())
