import sys; sys.modules["mujoco"]=None
import json,copy
from pathlib import Path
sys.path[:0]=["experiments/E9_scored_g4/pilot_r4","src"]
import proof_run_a as PA
S3=Path("/mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs/out/aim3/d887114")
print("inputs:",PA.inputs(S3)); old=json.loads((S3/"SEALED_tour.json").read_bytes()); A=PA.arrays_of(S3,"SEALED_tour")
first=old["A7d_log"][0]["k"]; e=old["A7d_log"][0]; print("first release",first,{k:(v if not isinstance(v,list) else len(v)) for k,v in e.items()},[ (w["mean_N"],w["apB_mm"]) for w in e["windows"]])
hits=[]
def walk(x,p=""):
    if isinstance(x,dict): [walk(v,f"{p}/{k}") for k,v in x.items()]
    elif isinstance(x,list): [walk(v,f"{p}[{i}]") for i,v in enumerate(x)]
    elif x in (e["t_decision"],e["mean_N"]) and not isinstance(x,bool): hits.append(p)
walk(old); print("where the first release's decision time or load stands:",hits)
# release force over the look after the first one: would the second look say ok?
z=A["signals"]; h=[k for k in z if k.startswith(f"H4_{first}|")]; t=z[f"H4_{first}|t"]; f=z[f"H4_{first}|f"][:,2]; ts=e["t_sep"]
import numpy as np
for a in range(4): m=(t>=ts+.15*a)&(t<ts+.15*(a+1)-1e-9); print("look",a+1,"mean fz untared",f[m].mean().round(3),"n",m.sum())
# made-up new record
new=copy.deepcopy(old)
for x in [new["A7d_log"][0]]+[y for y in new["handoff_logs"][str(first)]["A7d"] if y.get("k",first)==first][:0]:
    w=x["windows"][0]; x.update(fingers_waited=1,present_rule={"result":"drop","t":w["t1"]}); x["windows"]=[{**w,"decision":"recheck"},{**w,"t0":w["t1"],"t1":w["t1"]+.15}]; x["t_decision"]=w["t1"]+.15
for x in new["A7d_log"][1:]: x["present_rule"]={"result":"ok","t":1}
new["online_rules"].update(A7d_fingers=True,aim="x"); new["aim"]={"angles_deg":{k[1:]:v for k,v in old["aimed_at"].items()},"not_aimed":{}}; new.pop("aimed_at")
new["turn_places"]={f"TURN_{t}":{n:{"cube_R":new["phase_end_core_pose"][f"TA_{t}"]["A"]["R"]} for n in ["before the grip","gripped",*[f"rolled {22.5*i:g}" for i in range(1,(8 if l["face"].endswith("2") else 4)+1)],"before opening"]} for t,l in new["turn_logs"].items()}
print("as it should be:",PA.compare(old,new,A,A))
def alt(f): n=copy.deepcopy(new); f(n); return PA.compare(old,n,A,A)[:2]
print("not_aimed wrong:",alt(lambda n:n["aim"].update(not_aimed={"t99":"x"}))); print("aim checksum wrong:",alt(lambda n:n["online_rules"].update(aim="other"))); print("fingers False:",alt(lambda n:n["online_rules"].update(A7d_fingers=False)))
print("log of the roll wrong (axis_B missing):",alt(lambda n:None)); print("watch rule on a later release:",alt(lambda n:n["A7d_log"][3].update(fingers_waited=1)))
print("other release's present_rule says drop:",alt(lambda n:n["A7d_log"][3].update(present_rule={"result":"drop","t":1})))
print("sim s",old["sim_time_s"],"recentre key",old.get("recentre")); print({k:len(old["A7d_log"][i]["windows"]) for i,k in enumerate([a["k"] for a in old["A7d_log"]])})
