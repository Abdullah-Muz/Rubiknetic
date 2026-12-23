"""D58 tests only: a three-start PR3 run built from PR2's REAL committed files (closure check N1, 2026-12-23; written
while PR3's start 3 ran, before any PR3 record was opened; nothing under pilot_r3/ is read).

`build(dest, launch)` copies experiments/E9_scored_g4/pilot_r2 (read only) into DEST and changes only what PR3's
three-start run changes:
  * names: PR2 -> PR3, seeds 28151-28160 -> 28163-28172 (record "seed" field; ledger, STARTS and log keys);
  * start 1: as PR2's (start 1 stopped after one record, exit 3); its head is the launch commit;
  * start 2: as PR2's start 2 (reconciles s28163 written by start 1: the ledger line {"start": 2, "reconciled": true},
    run.py apply_resume), writes s28164 (start_k 2), then is killed: one INTERRUPTED BrokenProcessPool line, exit 3;
  * start 3: the manual resume at the launch commit: 8 of 10 to run, nothing reconciled, records s28165-s28172 with
    start_k 3 and ledger lines {"start": 3, "reconciled": false}, "complete:" and exit 0.
Record bytes change (seed, start_k), so every ledger / STARTS sha256 is recomputed from the new bytes. Array files are not
copied (section b does not read them). `section_b(dest)` runs D36 report.py's own discover + section_b (no manifest:
the runner's resume checks are not run) and round2's kill_resume_check on it.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
PR2 = WT / "experiments" / "E9_scored_g4" / "pilot_r2"
D36 = WT / "experiments" / "D36_pilot_report"
BPP = "INTERRUPTED after 17170 s: BrokenProcessPool: A process in the process pool was terminated abruptly"
OFF = 28163 - 28151


def _seed(s: int) -> int:
    return s + OFF


def _key(text: str) -> str:
    """PR2 -> PR3 and s28151-s28160 -> s28163-s28172 wherever they stand (keys, paths, log lines)."""
    return re.sub(r"(?<![0-9a-f])s(2815[1-9]|28160)(?!\d)", lambda m: f"s{_seed(int(m[1]))}",
                  text.replace("PR2", "PR3"))


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def build(dest: Path, launch: str, *, launch_utc: str = "2026-12-22T17:16:02Z", trials: bool = True,
          start3_records: int = 8) -> dict:
    """Write DEST/logs, DEST/run/results (and DEST/trials.json); return {'logs', 'results', 'shas'}."""
    logs, res = dest / "logs", dest / "run" / "results"
    (res / "PR3").mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    pr2_head = "2276c247782d8b2cc96298f9b75b7ba79af4352c"
    shas = {}
    for s in range(28151, 28161):
        d = json.loads((PR2 / "run" / "results" / "PR2" / f"s{s}.json").read_text(encoding="utf-8"))
        d["seed"] = _seed(s)
        d["start_k"] = 1 if s == 28151 else 2 if s == 28152 else 3
        if d["start_k"] == 3 and s - 28152 > start3_records:
            continue
        b = json.dumps(d).encode()
        (res / "PR3" / f"s{_seed(s)}.json").write_bytes(b)
        shas[f"s{_seed(s)}"] = _sha(b)
    led = []
    for x in (PR2 / "run" / "results" / "LEDGER.txt").read_text(encoding="utf-8").splitlines():
        o = json.loads(x)
        tid = f"s{_seed(int(o['tid'][1:]))}"
        if tid not in shas:
            continue
        o.update(exp="PR3", tid=tid, sha256=shas[tid], start=2 if tid in ("s28163", "s28164") else 3)
        led.append(json.dumps(o, sort_keys=True))
    (res / "LEDGER.txt").write_text("".join(x + "\n" for x in led), encoding="utf-8")
    st = [json.loads(x) for x in (PR2 / "run" / "results" / "STARTS.txt").read_text(encoding="utf-8").splitlines()]
    st[0]["head"] = launch
    st[1] = json.loads(_key(json.dumps(st[1])))
    for r in st[1]["reconciled"]:
        r["sha256"] = shas["s28163"]
    for o in st[1]["orphans"]:
        o["sha256"] = shas["s28163"]
    s3 = json.loads(json.dumps(st[1]))
    s3.update(k=3, head=launch, time="2026-12-23T01:52:30+00:00", orphans=[], reconciled=[], stopped_workers=[],
              present=[["PR3", "s28163"], ["PR3", "s28164"]])
    (res / "STARTS.txt").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in (st[0], st[1], s3)),
                                    encoding="utf-8")
    (res / "_interrupted").mkdir(exist_ok=True)
    for o in st[1]["orphans"]:
        (res / o["moved_to"]).write_bytes((res / "PR3" / "s28163.json").read_bytes())
    head = (PR2 / "logs" / "HEAD_at_launch.txt").read_text(encoding="utf-8")
    head = head.replace(pr2_head, launch).replace("2026-12-18T20:33:15Z", launch_utc) + "label PR3\n"
    (logs / "HEAD_at_launch.txt").write_text(head, encoding="utf-8")
    (logs / "start1.log").write_text((PR2 / "logs" / "start1.log").read_text(encoding="utf-8").replace(
        pr2_head, launch), encoding="utf-8")
    two = (PR2 / "logs" / "start2.log").read_text(encoding="utf-8").replace(
        "da155abd6e92215db9eec80183b52a81cd64ef40", launch)
    cut = two.index("RECORD PR2/s28153")                      # start 2 wrote s28164, then was killed
    two = _key(two[:cut]) + BPP + "\nstart2 exit 3\n"
    (logs / "start2.log").write_text(two, encoding="utf-8")
    rest = (PR2 / "logs" / "start2.log").read_text(encoding="utf-8")
    body = _key(rest[rest.index("RECORD PR2/s28153"):rest.index("complete:")])
    n3 = sum(1 for s in shas if int(s[1:]) >= 28165)
    if n3 < 8:
        body = "".join(x + "\n" for x in body.splitlines() if not x.startswith("RECORD")
                       or int(x.split()[1].split("/s")[1]) < 28165 + n3)
    three = (f"start 3: commit {launch}+smoke; 8 of 10 trials to run; orphans moved 0; ledger lines reconciled 0; "
             f"workers stopped 0\n" + body + f"complete: {n3} records written this start in 41000 s\nstart3 exit 0\n")
    (logs / "start3.log").write_text(three, encoding="utf-8")
    (logs / "PILOT_DONE").write_text("DONE\n", encoding="utf-8")
    if trials:
        t = json.loads(_key((PR2 / "trials.json").read_text(encoding="utf-8")))
        for x in t["trials"]:
            x["seed"] = int(x["tid"][1:])
        (dest / "trials.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
    return {"logs": logs, "results": res, "shas": shas}


def _report_module():
    spec = importlib.util.spec_from_file_location("d36_report_v8fixture", D36 / "report.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def section_b(dest: Path, trials: Path | None = None) -> tuple[dict, dict, list]:
    """(section b, kill_resume_check, items) by D36 report.py and round2.py themselves, on DEST."""
    R = _report_module()
    ctx = R.discover(dest / "run" / "results", logs=dest / "logs", trials=trials or dest / "trials.json")
    b = R.section_b(ctx)
    kr = R.mod("round2").kill_resume_check(b, ctx["items"], True)
    return b, kr, ctx["items"]


# ---- cause files (tests only): raw kernel lines in `dmesg -T` form, printed 21 minutes slow -------------------------
OFFSET_S = -21 * 60                    # printed time minus UTC: the kernel clock ran about 21 minutes slow
HEADER = ("[Tue Dec 23 00:36:01 2026] [  pid  ]   uid  tgid total_vm      rss rss_anon rss_file rss_shmem "
          "pgtables_bytes swapents oom_score_adj name")


def row(pid, rss, swapents=0, name="python3", t="00:36:01"):
    return (f"[Tue Dec 23 {t} 2026] [{pid:>7}]  1000 {pid} {rss * 3} {rss} {rss - 100} 100 0 1835008 {swapents} 0 "
            f"{name}")


def kill_line(pid=81234, name="python3", anon_kb=641234, t="00:36:01", total_vm=None, adj=0):
    # worker size by default (PR3's worker: VmSize 1,127,680 kB); larger anon-rss keeps total-vm in the rule's range so
    # that the rule's (arithmetically impossible) "more than 1.5 GB" branch can be tested as written
    vm = total_vm if total_vm is not None else 1127680 if anon_kb < 1_000_000 else 1_400_000
    return (f"[Tue Dec 23 {t} 2026] Out of memory: Killed process {pid} ({name}) total-vm:{vm}kB, "
            f"anon-rss:{anon_kb}kB, file-rss:0kB, shmem-rss:0kB, UID:1000 pgtables:1800kB"
            + ("" if adj is None else f" oom_score_adj:{adj}"))


def kern(anon_kb=641234, name="python3", t="00:36:01", table=True, victim_swapents=0, others=20, other_rss=250000,
         extra=(), total_vm=None, adj=0, pid=81234):
    """An OOM event: the process table (others x other_rss pages of helpers, plus the victim), then the kill line."""
    lines = [f"[Tue Dec 23 {t} 2026] polypanda invoked oom-killer: gfp_mask=0x140cca, order=0, oom_score_adj=0"]
    if table:
        lines += [HEADER] + [row(70000 + i, other_rss, 2000, "python", t) for i in range(others)]
        lines.append(row(pid, anon_kb // 4, victim_swapents, name, t))
    lines.append(f"[Tue Dec 23 {t} 2026] oom-kill:constraint=CONSTRAINT_NONE,task={name},pid={pid},uid=1000")
    lines.append(kill_line(pid, name, anon_kb, t, total_vm, adj))
    return lines + list(extra)


def cause_doc(lines=None, offset_s=OFFSET_S, drop=(), **upd) -> dict:
    d = {"ruling": "V8", "event": "PR3 start 2 killed 2026-12-23T00:57:19Z", "written_utc": "2026-12-23T02:00:00Z",
         "read_by": "the user", "ledger_lines_when_written": 4,
         "kernel_log": {"source": "dmesg -T", "command": "sudo dmesg -T | sed -n '/invoked oom-killer/,/Killed process/p'",
                        "clock_offset_s": offset_s, "clock_basis": "a /dev/kmsg mark written at a known UTC time",
                        "lines": list(kern() if lines is None else lines)},
         "notes": []}
    d.update(upd)
    for k in drop:
        d.pop(k)
    return d


def commit_cause(repo: Path, data: bytes, when: str, ref: str = "g4-post-pr3-plan") -> None:
    """Commit DATA as experiments/D58_pr3_rca/PR3_V8_CAUSE.json on REF of REPO at WHEN (UTC, ...Z), without touching
    its HEAD, index or working tree."""
    import os
    import subprocess
    if not (repo / ".git").exists():
        repo.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
    dd = when[:-1] + " +0000"
    e = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
         "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
         "GIT_INDEX_FILE": str(repo / ".git" / "v8index"), "GIT_COMMITTER_DATE": dd, "GIT_AUTHOR_DATE": dd}

    def g(*a, inp=b""):
        return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, input=inp,
                              env=e).stdout.decode().strip()
    blob = g("hash-object", "-w", "--stdin", inp=data.replace(b"\r\n", b"\n"))     # git's autocrlf commits LF
    parent = subprocess.run(["git", "-C", str(repo), "rev-parse", "-q", "--verify", f"refs/heads/{ref}"],
                            capture_output=True, text=True, env=e).stdout.strip()
    g("read-tree", *([parent] if parent else ["--empty"]))
    g("update-index", "--add", "--cacheinfo", f"100644,{blob},experiments/D58_pr3_rca/PR3_V8_CAUSE.json")
    commit = g("commit-tree", g("write-tree"), *(["-p", parent] if parent else []), "-m", "cause")
    g("update-ref", f"refs/heads/{ref}", commit)


def cause(where: Path, repo: Path, doc: dict | None = None, raw=None, when="2026-12-23T02:05:00Z", commit=True,
          crlf=False) -> Path:
    """Write a cause file at WHERE (from DOC, or RAW text/bytes) and commit it in REPO at WHEN."""
    where.parent.mkdir(parents=True, exist_ok=True)
    data = raw.encode() if isinstance(raw, str) else raw if raw is not None else (
        json.dumps(doc if doc is not None else cause_doc(), indent=1) + "\n").encode()
    if crlf:
        data = data.replace(b"\n", b"\r\n")
    where.write_bytes(data)
    if commit:
        commit_cause(repo, data, when)
    return where


def rejudge(b: dict, items: list) -> dict:
    """round2.kill_resume_check on a (changed) section b, as D36 report.py calls it."""
    return _report_module().mod("round2").kill_resume_check(b, items, True)
