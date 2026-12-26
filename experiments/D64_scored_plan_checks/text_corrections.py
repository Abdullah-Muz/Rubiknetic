"""D64: the proposed text corrections (``text_corrections.json``): do they still fit, apply one group, check afterwards that nothing else changed. No MuJoCo.

  python -B text_corrections.py check   --code CODE [--ref main]                 changes nothing. Group "now" is tried on REF, the other groups on the pre-registration draft after the freeze patches
  python -B text_corrections.py apply   --code CODE --group now                  replaces the texts in the working files of CODE; writes nothing unless every file is as in its last commit and every old text occurs exactly once
  python -B text_corrections.py applied --code CODE --group now [--ref HEAD]     afterwards, before the commit: exactly these replacements and nothing else, against REF
  python -B text_corrections.py page                                             writes the list in TEXT_CORRECTIONS_PROPOSAL.md anew
Exit codes: 0 in order; 1 something does not fit (``apply`` then has written nothing).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRAFT = "experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md"
P = "experiments/E9_scored_g4/patches/"
SERIES = ("01R_appendix_B_recommended_set_variant_b", "04_reason_mapping_A_criteria", "05_reason_mapping_B_section_order", "09_reason_mapping_D")
LAST = ("freeze_commit/RW7_prereg_crash_rules_1_to_4", "freeze_commit/RW8_prereg_limitation_18_stored_state")
EITHER = ("freeze_commit/RW4A_prereg_cap_report_and_continue_120", "freeze_commit/RW4B_prereg_cap_report_and_continue_new_value")
MARK = "<!-- corrections: written by text_corrections.py -->\n"


def git(code: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(code), *a], capture_output=True)


def shown(code: Path, ref: str, file: str) -> str:
    p = git(code, "show", f"{ref}:{file}")
    if p.returncode:
        raise SystemExit(f"{ref}:{file} cannot be read")
    return p.stdout.decode("utf-8")


def load(group: str | None = None) -> list:
    return [c for c in json.loads((HERE / "text_corrections.json").read_bytes())["corrections"] if group in (None, c["group"])]


def replace(text: str, C: list) -> tuple[str, list]:
    """(the text with all replacements, problems). Every old text must occur exactly once in the text as it was, and still when its turn comes."""
    bad = [f"{c['number']}: old text occurs {text.count(c['old'])} times" for c in C if text.count(c["old"]) != 1]
    for c in C:
        if not bad and text.count(c["old"]) != 1:
            bad.append(f"{c['number']}: another correction changes its old text")
        text = text.replace(c["old"], c["new"], 1)
    return text, bad


def lost_numbers(c: dict) -> list:
    """Numbers of the old text that the new one does not show any more."""
    n = lambda s: re.findall(r"\d+(?:\.\d+)?", s)  # noqa: E731
    return sorted(set(n(c["old"])) - set(n(c["new"])))


def patched_drafts(code: Path, base: str, patches: str) -> dict:
    """The pre-registration draft after the waiting freeze patches, with each of the two forms of RW4."""
    out = {}
    for e in EITHER:
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / DRAFT
            f.parent.mkdir(parents=True)
            f.write_text(shown(code, base, DRAFT), encoding="utf-8", newline="\n")
            for name in (*SERIES, e, *LAST):
                r = subprocess.run(["git", "-c", "core.autocrlf=false", "apply", f"--include={DRAFT}", "-"], cwd=t, input=git(code, "show", f"{patches}:{P}{name}.patch").stdout, capture_output=True)
                if r.returncode:
                    raise SystemExit(f"{name} does not apply to {base} any more: {r.stderr.decode()[:200]}")
            out[e.split("/")[1][:4]] = f.read_bytes().decode("utf-8")
    return out


def check(a) -> int:
    bad, texts = [], {}
    for c in load("now"):
        texts.setdefault(c["file"], shown(a.code, a.ref, c["file"]))
    for f, text in texts.items():
        own = [c for c in load("now") if c["file"] == f]
        if all(text.count(c["new"]) == 1 for c in own):
            print(f"      now     {f}: {', '.join(c['number'] for c in own)} already applied on {a.ref}, each new text exactly once")
            continue
        _, b = replace(text, own)
        bad += b
        for c in load("now"):
            if c["file"] == f:
                print(f"{c['number']:>4}  now     {f}:{text[: text.find(c['old'])].count(chr(10)) + 1}  occurs {text.count(c['old'])} time(s); lines added {c['new'].count(chr(10)) - c['old'].count(chr(10))}")
    late = [c for c in load() if c["group"] != "now"]
    for name, text in patched_drafts(a.code, a.base, a.patches).items():
        _, b = replace(text, late)
        bad += [f"after {name}: {x}" for x in b]
        print(f"      freeze  {DRAFT} of {a.base} after all patches with {name}: " + ", ".join(f"{c['number']} occurs {text.count(c['old'])} time(s)" for c in late))
    for c in load():
        if (n := lost_numbers(c)):
            bad.append(f"{c['number']}: the old number(s) {', '.join(n)} are no longer visible")
    print("ALL IN ORDER; every old number stays visible" if not bad else "PROBLEMS:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


def apply(a) -> int:
    out, bad = {}, []
    for f in sorted({c["file"] for c in load(a.group)}):
        raw = (a.code / f).read_bytes()
        crlf = b"\r\n" in raw
        text = raw.decode("utf-8").replace("\r\n", "\n")
        if text != shown(a.code, "HEAD", f).replace("\r\n", "\n"):
            bad.append(f"{f}: differs from the last commit")
        new, b = replace(text, [c for c in load(a.group) if c["file"] == f])
        bad += [f"{f}: {x}" for x in b]
        out[f] = (new.replace("\n", "\r\n") if crlf else new).encode("utf-8")
    if bad:
        print("NOTHING WRITTEN:\n  " + "\n  ".join(bad))
        return 1
    for f, data in out.items():
        (a.code / f).write_bytes(data)
        print(f"changed: {f}")
    return 0


def applied(a) -> int:
    bad = []
    for f in sorted({c["file"] for c in load(a.group)}):
        want, b = replace(shown(a.code, a.ref, f).replace("\r\n", "\n"), [c for c in load(a.group) if c["file"] == f])
        now = (a.code / f).read_bytes().decode("utf-8").replace("\r\n", "\n")
        bad += [f"{f}: {x}" for x in b] + ([f"{f}: is not {a.ref} with exactly these replacements"] if now != want else [])
    rest = [x for x in git(a.code, "diff", "--name-only", a.ref).stdout.decode().split("\n") if x and x not in {c["file"] for c in load(a.group)}]
    print(f"{len(load(a.group))} corrections of group {a.group!r} are in, and nothing else in these files" if not bad else "NOT IN ORDER:\n  " + "\n  ".join(bad))
    if rest:
        print("Other changed files, not from here: " + ", ".join(rest))
    return 1 if bad else 0


def page(_a) -> int:
    f, names = HERE / "TEXT_CORRECTIONS_PROPOSAL.md", json.loads((HERE / "text_corrections.json").read_bytes())["groups"]
    head, _, tail = f.read_text(encoding="utf-8").split(MARK)
    L = []
    for g, name in names.items():
        L += [f"### Group \"{g}\": {name}", ""]
        for c in load(g):
            L += [f"**{c['number']}.** `{c['file']}`" + (f" ({c['note']})" if c["note"] else ""), "", "Old:", "````text", c["old"].rstrip("\n"), "````", "New:", "````text", c["new"].rstrip("\n"), "````", ""]
    f.write_text(head + MARK + "\n".join(L) + "\n" + MARK + tail, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["check", "apply", "applied", "page"])
    ap.add_argument("--code", type=Path)
    ap.add_argument("--group", choices=["now", "freeze", "d64"])
    ap.add_argument("--ref")
    ap.add_argument("--base", default="origin/g4-freeze-prep")
    ap.add_argument("--patches", default="origin/g4-freeze-r3")
    a = ap.parse_args()
    if a.what != "page" and not a.code or a.what in ("apply", "applied") and not a.group:
        ap.error(f"{a.what} needs --code" + (" and --group" if a.what != "check" else ""))
    a.ref = a.ref or ("main" if a.what == "check" else "HEAD")
    sys.exit({"check": check, "apply": apply, "applied": applied, "page": page}[a.what](a))
