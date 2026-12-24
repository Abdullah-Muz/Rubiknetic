"""Source of the crooked cube (docs/G4_SOURCE_OF_THE_CROOKED_CUBE_2026-12-24.md; DEVELOPMENT; UNSCORED). Poses of all phases out of the records (only read) into rec.pkl in the current folder, never committed. Run: PYTHONPATH=src python get.py, then the others in the same folder.

lib: events of a tour. world: true pose of arm A s hand in the room. g: split of a pair of handoffs. h: offsets, chain, fitted rule. k: factors from P-233. l: twist of half turns. m: what the controller could know. n: what pressing could reach
(needs press_forces.py of D62). p: tables. q: another place of contact. r: P-233 s turns. No MuJoCo."""
import json, pickle
from pathlib import Path
import numpy as np
E=Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4"); O=[]
for name,d in (("D10","pilot_d10/run/results/D10"),("PR2","pilot_r2/run/results/PR2"),("PR3","pilot_r3/run/results/PR3")):
    for f in sorted((E/d).glob("s*.json")):
        r=json.loads(f.read_bytes()); p=json.loads(Path(r["plan"]).read_bytes())
        ops=[dict(op=o["op"],move=o.get("move"),side=o.get("side"),A=o.get("A_gid"),B=o.get("B_gid"),keys=list(o)) for o in p["ops"]]
        O.append(dict(set=name,tour=f.stem,hold=r["hold"],pe=[(k,v["t"],{s:(np.array(v[s]["R"]),np.array(v[s]["p_mm"])) for s in ("A","B")},v.get("res")) for k,v in r["phase_end_core_pose"].items()],ops=ops,steps=p["steps"],
              turns={k:(v["face"],v.get("side","+x"),v["move"].get("core_rot_deg")) for k,v in r["turn_logs"].items() if v.get("move")},stages=r["stages"],hl={k:{a:b for a,b in (v.items() if isinstance(v,dict) else [])if a in("B_target_offset_mm",)} for k,v in (r["handoff_logs"].items() if isinstance(r["handoff_logs"],dict) else [])}))
        del r
pickle.dump(O,open("rec.pkl","wb"))
o=O[0]; print(len(O),[(x["set"],x["tour"],x["hold"]) for x in O]); print([k for k,*_ in o["pe"]][:60]); print(o["ops"][:6]); print(o["steps"][0]["edge"],o["steps"][0].keys())
