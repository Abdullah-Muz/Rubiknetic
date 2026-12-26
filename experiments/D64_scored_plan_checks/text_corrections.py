"""D64: checks that the proposed text corrections (``text_corrections.json``) still fit, and writes the page for people. Changes no text of the project. No MuJoCo.

  python -B text_corrections.py check --code CODE [--ref main] [--patches origin/g4-freeze-r3]     does every old text occur exactly once in that version, and do the waiting freeze patches still fit afterwards?
  python -B text_corrections.py page                                                               writes TEXT_CORRECTIONS_PROPOSAL.md anew
Exit codes: 0 every old text occurs exactly once and no patch fits worse than before; 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def git(code: Path, *a: str, **k) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "--no-optional-locks", "-c", "safe.directory=*", "-c", "core.autocrlf=false", "-C", str(code), *a], capture_output=True, **k)


def frozen_paths(code: Path, ref: str) -> list:
    """Every path in a list named FROZEN_PATHS of a runner on that version (G1, G2, G4), read as text."""
    out = []
    for f in git(code, "grep", "-l", "FROZEN_PATHS", ref, "--", "experiments/*.py").stdout.decode().split():
        src = git(code, "show", f).stdout.decode()
        for part in src.split("FROZEN_PATHS")[1:]:
            block = part[: part.find("\n]")] if part.lstrip(" =").startswith("[") else ""
            out += [(f.split(":", 1)[1], x) for x in block.split('"')[1::2] if "/" in x]
    return out


def check(a) -> int:
    C, bad, new = json.loads((HERE / "text_corrections.json").read_bytes())["corrections"], 0, {}
    frozen = frozen_paths(a.code, a.ref)
    for c in C:
        text = git(a.code, "show", f"{a.ref}:{c['file']}").stdout.decode("utf-8")
        n, m = text.count(c["old"]), text[: text.find(c["old"])].count("\n") + 1
        hit = sorted({f for f, p in frozen if c["file"] == p or c["file"].startswith(p.rstrip("/") + "/")})
        bad += n != 1
        print(f"{c['number']:>4}  {c['file']}:{m if n else '-'}  occurs {n} time(s)  {'FROZEN by ' + ', '.join(hit) if hit else 'in no frozen list'}  [{c['state']}]")
        if c["state"] != "NOT YET":
            new[c["file"]] = new.get(c["file"], text).replace(c["old"], c["new"], 1)
    print(f"frozen lists read: {len({f for f, _ in frozen})} files, {len(frozen)} entries")
    if a.patches:
        for name in git(a.code, "ls-tree", "-r", "--name-only", a.patches).stdout.decode().split("\n"):
            if not name.endswith(".patch"):
                continue
            p = git(a.code, "show", f"{a.patches}:{name}").stdout
            for f in new:
                if f"--- a/{f}".encode() not in p:
                    continue
                for ref in (a.ref, *a.base):
                    before = git(a.code, "show", f"{ref}:{f}").stdout
                    after = before.decode("utf-8")
                    miss = [c["number"] for c in C if c["file"] == f and c["state"] != "NOT YET" and after.count(c["old"]) != 1]
                    for c in C:
                        if c["file"] == f and c["state"] != "NOT YET":
                            after = after.replace(c["old"], c["new"], 1)
                    fits = []
                    for data in (before, after.encode("utf-8")):
                        with tempfile.TemporaryDirectory() as t:
                            (Path(t) / f).parent.mkdir(parents=True)
                            (Path(t) / f).write_bytes(data)
                            fits.append(subprocess.run(["git", "apply", "--check", f"--include={f}", "-"], cwd=t, input=p, capture_output=True).returncode == 0)
                    bad += fits[0] and not fits[1]
                    print(f"  patch {name.split('/')[-1]} on {ref}: fits before {fits[0]}, after the corrections {fits[1]}" + (f"; old text not exactly once there: {miss}" if miss else ""))
    print("ALL OLD TEXTS FIT" if not bad else f"{bad} PROBLEM(S)")
    return 1 if bad else 0


def page() -> int:
    d = json.loads((HERE / "text_corrections.json").read_bytes())["corrections"]
    head, tail = (HERE / "TEXT_CORRECTIONS_PROPOSAL.md").read_text(encoding="utf-8").split("<!-- corrections: written by text_corrections.py -->\n")[0::2]
    L = []
    for c in d:
        L += [f"### {c['number']}. `{c['file']}`", "", f"State: **{c['state']}**. Reader: {c['reader']}." + (f" Note: {c['why']}." if c["why"] else ""), "", "Old:", "````text", c["old"].rstrip("\n"), "````", "New:", "````text", c["new"].rstrip("\n"), "````", ""]
    mark = "<!-- corrections: written by text_corrections.py -->\n"
    (HERE / "TEXT_CORRECTIONS_PROPOSAL.md").write_text(head + mark + "\n".join(L) + "\n" + mark + tail, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["check", "page"])
    ap.add_argument("--code", type=Path)
    ap.add_argument("--ref", default="main")
    ap.add_argument("--patches")
    ap.add_argument("--base", nargs="*", default=[], help="further versions on which the patches are tried")
    a = ap.parse_args()
    if a.what == "check" and not a.code:
        ap.error("check needs --code")
    sys.exit(check(a) if a.what == "check" else page())
