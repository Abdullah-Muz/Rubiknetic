"""Run B: several stored plans of round 3 compiled in the guard, one after the other, each compared with the stored one (UNSCORED; PROPOSAL; G6_RUN_B_CARD_2026-12-26.md).

  python -B g6_run_b.py --plans 528163,528165 --status                                     what is done; starts nothing
  python -B g6_run_b.py --plans 528163,528165 --model CHECKOUT --approval P-NNN            THE RUN. Needs the user's yes in a row on main that names every plan. In a window of its own

Each plan is a run of ``g6_compile_one.py`` of its own, with all its checks, limits and results; this program only gives the order. A plan that is SAME already is passed over, so the same command goes on
after a stop. **It ends at the first thing that is not SAME,** and gives that code: 41 DIFFERENT, 42 NOT FINISHED, 43 REFUSED, 44 PROGRAM ERROR. 0: all are SAME. 45: --status."""
from __future__ import annotations

import argparse
import ctypes
import json
import signal
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_compile_one as ONE  # noqa: E402

COMMAND = [sys.executable, "-B", str(HERE / "g6_compile_one.py")]
ROUND_3_S = {528163: 1244, 528164: 888, 528165: 1277, 528166: 1508, 528167: 1238, 528168: 1653, 528169: 1358, 528170: 961, 528171: 1195, 528172: 1025}         # the ordinary compile, three side by side
PACE = 622.3 / 887.9                                                   # run A against round 3


def results(seed: int) -> list[dict]:
    out = []
    for f in sorted(ONE.RESULTS.glob(f"g6_compile_one_{seed}_*.json")):
        try:
            out.append({**json.loads(f.read_text(encoding="utf-8")), "file": f.name})
        except (OSError, ValueError):
            out.append({"result": "NOT READABLE", "file": f.name})
    return out


def is_same(seed: int) -> bool:
    """SAME with today's guard and today's list."""
    return any(r.get("exit_code") == ONE.SAME and r.get("inside_sha256") == ONE.GU.CHILD_SHA256 and r.get("list_sha256") == ONE.GU.sha256(ONE.CS.LIST) for r in results(seed))


def status(plans: list[int]) -> str:
    lines = []
    for s in plans:
        last = (results(s) or [{}])[-1]
        what = "SAME" if is_same(s) else last.get("result", "not begun")
        lines.append(f"  seq_{s}  {what:<14} {last.get('seconds', '')!s:>7}{' s' if 'seconds' in last else ''}")
    left = [s for s in plans if not is_same(s)]
    return "\n".join([*lines, f"  {len(plans) - len(left)} of {len(plans)} are SAME; left: about {sum(ROUND_3_S[s] for s in left) * PACE / 60:.0f} minutes at the pace of run A, {sum(ROUND_3_S[s] for s in left) / 60:.0f} at that of round 3"])


def end_with_me() -> None:
    ctypes.CDLL(None).prctl(1, signal.SIGTERM, 0, 0, 0)               # if this program is killed, the run is ended too, in good order


def one(seed: int, model: Path, pid: str, patient: bool = False) -> int:
    p = subprocess.Popen([*COMMAND, "--model", str(model), "--run", "--approval", pid, "--plan", str(seed), *["--patient"] * patient], preexec_fn=end_with_me)
    asked = []

    def stop(number, _frame):
        """The window, or Ctrl-C, reaches the run by itself; a signal to this program alone is handed on. Then its end is waited for: it writes its result."""
        asked.append(number)
        p.send_signal(signal.SIGTERM)
    before = {s: signal.signal(s, stop) for s in ONE.ENDS}
    try:
        while True:
            try:
                code = p.wait()
                break
            except InterruptedError:
                continue
    finally:
        for s, h in before.items():
            signal.signal(s, h)
    return ONE.NOT_FINISHED if asked and code == ONE.SAME else code if code >= 0 else ONE.NOT_FINISHED


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plans", required=True, help="numbers with commas, in the order in which they are run")
    ap.add_argument("--model", type=Path)
    ap.add_argument("--approval", metavar="P-NNN")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)
    try:
        plans = [int(x) for x in a.plans.split(",")]
    except ValueError:
        plans = []
    if not plans or len(set(plans)) != len(plans) or not set(plans) <= set(ONE.PLANS) - {ONE.RUN_A}:
        print("REFUSED: --plans must name plans of round 3, each once, and not that of run A")
        return ONE.REFUSED
    ONE.say(status(plans))
    if a.status:
        ONE.say(f"  {ONE.at_work()}" if ONE.at_work() else "  no window of these programs is at work")
        return ONE.DRY
    if a.model is None:
        ap.error("--model is needed")
    try:
        with ONE.only_one("sequence"):
            code = in_order(plans, a)
    except ONE.Refused as e:
        ONE.say(f"REFUSED: {e}")
        code = ONE.REFUSED
    if code != ONE.SAME:
        ONE.say(ONE.REPORT)
    return code


def in_order(plans: list[int], a: argparse.Namespace) -> int:
    bad = [p for s in plans for p in ONE.approval_problems(a.approval, s)]     # all at once, before the first one begins
    if bad:
        ONE.say("REFUSED:\n  " + "\n  ".join(dict.fromkeys(bad)))
        return ONE.REFUSED
    begun = False
    for s in plans:
        if is_same(s):
            continue
        ONE.say(f"\n=== seq_{s}")
        code, begun = one(s, a.model, a.approval, begun), True                 # the first one is refused at once: somebody sits at the window
        if code != ONE.SAME or not is_same(s):
            word = ONE.WORD.get(code, f"code {code}") if code != ONE.SAME else "no result file"
            ONE.say(f"\nSTOPPED at seq_{s}: {word}. No further plan is begun.\n{status(plans)}")
            return code or ONE.PROGRAM_ERROR
    ONE.say(f"\nALL SAME\n{status(plans)}")
    return ONE.SAME


if __name__ == "__main__":
    sys.exit(main())
