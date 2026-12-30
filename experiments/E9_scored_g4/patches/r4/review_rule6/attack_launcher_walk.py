"""Second reading: one power cut and the resume through the real launcher (stand-in for run.py); the operator pastes only what is printed."""
import os, re, signal, subprocess, sys, time
from pathlib import Path
ROOT = Path.cwd(); sys.path[:0] = [str(ROOT), str(ROOT / "experiments/E9_scored_g4")]
import test_run_scored as T
from test_run_scored import _repo, _env, _launch, LOGS
def test_walk(tmp_path):
    repo, fc = _repo(tmp_path); env = _env(tmp_path, repo, fc); L = repo / LOGS
    (tmp_path / "stand_in.py").write_text("import time\nprint('stand-in: flying', flush=True)\ntime.sleep(60)\n")
    p = subprocess.Popen(["bash", str(repo / "experiments/E9_scored_g4/run_scored.sh")], cwd=repo, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        time.sleep(0.2)
        if (L / "start1.log").exists() and "flying" in (L / "start1.log").read_text(): break
    for pid in T._marked(env["TEST_MARK"]):                          # the power cut: everything of this launch is gone at once
        try: os.kill(pid, signal.SIGKILL)
        except OSError: pass
    p.wait(); print("\n@@ log after the cut:", (L / "start1.log").read_text().splitlines(), end="")
    env = _env(tmp_path, repo, fc)
    r = _launch(repo, env); print("\n@@ same command again:", r.returncode, r.stderr.strip()[-190:], end="")
    r = _launch(repo, env, "--resume"); print("\n@@ --resume:", r.returncode, r.stderr.strip()[-330:], end="")
    m = re.search(r"begins '(.*?: outside \| )'", r.stderr)[1]; (L / "INTERRUPTIONS.txt").write_text(m + "power cut, boot id changed\n"); print("\n@@ written:", m, end="")
    r = _launch(repo, env, "--resume"); print("\n@@ --resume:", r.returncode, sorted(x.name for x in L.iterdir()), end="")
    r = _launch(repo, env, "--resume"); print("\n@@ once more after the end:", r.returncode, r.stderr.strip()[-120:], end="")
