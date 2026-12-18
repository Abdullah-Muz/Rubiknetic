"""D48: fit the PR2 worker's VmRSS growth per wall second from rss_pr2.log (read-only /proc samples) and convert it
to MiB per simulated second for an assumed RTF range (D10: 0.055-0.085). UNSCORED; one partial tour."""
import sys
from pathlib import Path

import numpy as np

log = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("rss_pr2.log"))
rows = [l.split() for l in log.read_text().splitlines() if l.strip()]
pid0 = rows[0][2]
rows = [r for r in rows if r[2] == pid0]
t = np.array([float(r[4]) for r in rows])
rss = np.array([float(r[6]) for r in rows]) / 1024.0          # MiB
hwm = np.array([float(r[8]) for r in rows]) / 1024.0
a, b = np.polyfit(t, rss, 1)
print(f"pid {pid0}: {len(t)} samples, etimes {t[0]:.0f}-{t[-1]:.0f} s, VmRSS {rss[0]:.1f}-{rss[-1]:.1f} MiB, "
      f"VmHWM end {hwm[-1]:.1f} MiB")
print(f"slope {a:.4f} MiB per wall s (end-to-end {(rss[-1]-rss[0])/(t[-1]-t[0]):.4f})")
for rtf in (0.055, 0.07, 0.085):
    print(f"  at RTF {rtf}: {a/rtf:.3f} MiB per simulated s (pre-F1/F2 1.161; D44 post-fix estimate 0.27)")
