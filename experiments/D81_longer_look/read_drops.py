"""D81: reads the deliberate drops by DROPS_RULES.md. No simulation.   python -B read_drops.py [--out out/drops]"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drops as D  # noqa: E402
import replay as P  # noqa: E402

inj, SERIES = D.inj, ["S1", "S2", "S3", "T1", "T2", "T3", "T4"]
LOST = ("dropped", "partial_load")


def one(out: Path, flight: str, copy: str) -> dict:
    meta = json.loads((out / f"{flight}_{copy}.json").read_text(encoding="utf-8"))
    z = np.load(out / f"{flight}_{copy}.npz")
    sig = {k[4:]: z[k] for k in z.files if k.startswith("sig|")}
    v, h4, tare = inj._rows_view(z["rows"], meta["phase_names"]), meta["phases"]["release"], float(sig["tare"][2])
    start = next(t for t, p in zip(v["t"], v["phase"]) if p == h4)
    before = [t for t in v["t"] if t < start]
    lab = inj.label_release(v["t"], v["tips"], v["core_z"], v["core_p_B"], v["core_R_B"], start, None, before[-1])
    t, f, a, b = sig[h4 + "|t"], sig[h4 + "|f"][:, 2] - tare, sig[h4 + "|apA"], sig[h4 + "|apB"]
    sep = inj.SEP_AP_VERT_MM if sig[h4 + "|padA_z"][0] > inj.PADA_Z_VERT else inj.SEP_AP_MM
    i = np.flatnonzero(a > sep)
    if not len(i):
        raise ValueError("arm A's fingers never parted")
    ts = float(t[i[0]])
    old, new = P.decide(t, f, b, ts, P.HORIZON_S), P.decide(t, f, b, ts, P.NEW_HORIZON_S)
    widths = [round(float(b[min(np.searchsorted(t, ts + P.WIN_S * (n + 1) - 1e-9), len(b) - 1)]), 2) for n in range(8)]
    r = {"flight": flight, "copy": copy, "label": lab["label"], "sub": lab.get("sub_label"), "lost_after_s": None if lab["t_loss"] is None else round(lab["t_loss"] - ts, 3),
         "moved_mm": lab.get("B_shift_mm_max"), "fell_mm": lab.get("core_drop_mm_end"), "old": old, "new": new, "B_width_at_looks_mm": widths, "error": meta["program_error"] or meta["harness_error"]}
    if meta["kind"] == "tour":
        own = [x for x in meta["A7d_log"] or [] if x.get("k") == meta["k"] and x.get("mode") != "watch"]
        r["robot"] = own[-1]["result"] if own else None
        if r["robot"] != new["decision"] or len(own[-1]["windows"]) != len(new["means_N"]):
            r["error"] = r["error"] or f"the robot says {r['robot']}, the replay {new['decision']}"
    return r


def word(rows: list, want: int) -> dict:
    bad = [f"{r['flight']} {r['copy']}: {r['error']}" for r in rows if r.get("error")]
    if bad or len(rows) != want:
        return {"word": "PROGRAM ERROR", "why": bad or [f"{len(rows)} of {want} releases"]}
    harm = [r for r in rows if r["label"] in (*LOST, "unclassified") and r["old"]["decision"] == "drop" and r["new"]["decision"] != "drop"]
    if harm:
        return {"word": "HARM", "why": [f"{r['flight']} {r['copy']}" for r in harm]}
    asked = [r for r in rows if r["label"] in LOST and r["old"]["decision"] == "drop"]
    if len(asked) < 5:
        return {"word": "SAYS NOTHING", "why": [f"{len(asked)} lost cubes that today's rule stops"]}
    return {"word": "STOPS THE SAME DROPS", "why": [f"{len(asked)} lost cubes, all stopped by both"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "out/drops"))
    out, rows = Path(ap.parse_args().out), []
    for f in SERIES:
        for c in ["clean", *D.COPIES]:
            try:
                rows.append(one(out, f, c))
            except Exception as e:  # noqa: BLE001
                rows.append({"flight": f, "copy": c, "error": f"{type(e).__name__}: {e}"})
    w = word(rows, len(SERIES) * (1 + len(D.COPIES)))
    print(w["word"], *w["why"], sep="\n  ")
    good = [r for r in rows if "label" in r]
    lost = [r for r in good if r["label"] in LOST]
    inb = lambda r: any(P.BAND[0] <= x <= P.BAND[1] for x in r["B_width_at_looks_mm"][3:])        # noqa: E731
    print("lost cubes:", len(lost), "| of these with B's fingers in the band at a look at or after 0.6 s:", [f"{r['flight']} {r['copy']}" for r in lost if inb(r)])
    print("lost, but both rules say held:", [f"{r['flight']} {r['copy']} ({r['lost_after_s']} s)" for r in lost if r["old"]["decision"] == r["new"]["decision"] == "ok"])
    print("held or slipped, but stopped (today's / longer look):", [f"{r['flight']} {r['copy']}: {r['old']['decision']}/{r['new']['decision']}" for r in good if r["label"] not in LOST and "drop" in (r["old"]["decision"], r["new"]["decision"])])
    for r in good:
        print(f"{r['flight']} {r['copy']:6s} {r['label']:12s} {str(r['sub'] or ''):22s} lost after {r['lost_after_s']} s, moved {r['moved_mm'] or 0:.2f} mm | old {r['old']['decision']} {r['old']['after_s']} | new {r['new']['decision']} {r['new']['after_s']} {r['new']['means_N']} | B {r['B_width_at_looks_mm']}")
    (out / "REPORT.json").write_text(json.dumps({**w, "rows": rows}, indent=1, default=inj._json_default), encoding="utf-8")
    return 0 if w["word"] != "PROGRAM ERROR" else 5


if __name__ == "__main__":
    sys.exit(main())
