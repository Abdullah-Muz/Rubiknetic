import sys; sys.modules["mujoco"]=None
import json,collections
from pathlib import Path
E=Path("experiments/E9_scored_g4"); D=Path("/mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs/out/aim3"); c=collections.Counter(); b=collections.Counter()
for n,f in (("D10","pilot_d10"),("PR2","pilot_r2"),("PR3","pilot_r3"),("AIM3",None)):
    for p in (sorted(D.glob("d??????/SEALED_tour.json")) if f is None else sorted((E/f/"run/results"/n).glob("s?????.json"))):
        r=json.loads(p.read_bytes())
        if r["hold"]!="c1": continue
        for a in r["A7d_log"]:
            w=a.get("windows")
            c[n,"releases"]+=1; c[n,"with windows"]+=w is not None; c[n,"ok later"]+=bool(w) and len(w)>1 and a["result"]=="ok"
print(dict(c)); print("with windows",sum(v for k,v in c.items() if k[1]=="with windows"),"all",sum(v for k,v in c.items() if k[1]=="releases"),"later",sum(v for k,v in c.items() if k[1]=="ok later"))
