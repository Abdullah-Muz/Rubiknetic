import sys; sys.modules["mujoco"]=None
# own table of one-layer turns, straight from the records; rotations by scipy, straight place by rounding instead of a search over 24
import json,numpy as np,pickle
from pathlib import Path
from scipy.spatial.transform import Rotation as Ro
M=Path("/mnt/c/dev/Rubiknetic"); D=Path("/mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs")
rv=lambda R: Ro.from_matrix(R).as_rotvec(degrees=True)
def tilt(R): R=np.array(R,float); return rv(R@np.round(R).T)
START=np.array([[0,0,1],[1,0,0],[0,1,0]],float)
def walk(rec,plan):
    pe=rec["phase_end_core_pose"]; H=START@np.round(np.array(pe["H0"]["A"]["R"])).T; tags=iter(rec["turn_logs"]); out={}
    for o in plan["ops"]:
        if o["op"]=="a_receive": H=np.round(np.array(o["plan"]["chosen"]["R_grasp"],float))
        elif o["op"]=="carry": H=np.round(np.array(o["plan"]["Qc"],float))@H
        elif o["op"]=="turn":
            t=next(tags,None)
            if t is None: break
            out[t]=(H,o["move"],o["side"])
    return out
def one(pe,mv,tag,H,face,side,**k):
    a,b=pe["TA_"+tag],pe["TURN_"+tag]; A0,A1=np.array(a["A"]["R"]),np.array(b["A"]["R"])
    Rb=lambda q: np.array(q["A"]["R"])@np.array(q["B"]["R"]).T      # B's hand axes in A's hand
    ax=lambda q: np.cross([0,0,-1.],Rb(q)[:,2])*180/np.pi
    w=rv(A1@A0.T); assert abs(np.linalg.norm(w)-mv["core_rot_deg"])<.02,(tag,np.linalg.norm(w),mv["core_rot_deg"])
    sw=rv(Rb(b)@Rb(a).T)                                             # how far B's hand turned, seen from A's hand
    return dict(k,tag=tag,face=face,side=side,q=2 if face[-1]=="2" else -1 if face[-1]=="'" else 1,W=H,c=tilt(A0),c1=tilt(A1),w=w,rot=mv["core_rot_deg"],b0=ax(a),b1=ax(b),swing=sw)
R=[]
for s,f in (("D10","pilot_d10"),("PR2","pilot_r2"),("PR3","pilot_r3")):
    for p in sorted((M/"experiments/E9_scored_g4"/f/"run/results"/s).glob("s*.json")):
        r=json.loads(p.read_bytes()); pl=json.loads((M/"experiments"/r["plan"].split("experiments/")[-1]).read_bytes()); H=walk(r,pl)
        for t,l in r["turn_logs"].items():
            if "TURN_"+t in r["phase_end_core_pose"] and "core_rot_deg" in l.get("move",{}): R.append(one(r["phase_end_core_pose"],l["move"],t,*H[t],set=s,tour=p.stem,hold=r["hold"],cell="record"))
for d in sorted((D/"out/aim3").glob("d??????")):
    r=json.loads((d/"SEALED_tour.json").read_bytes()); H=walk(r,json.loads((D/f"aim3_plans/seq_{d.name[1:]}.json").read_bytes()))
    for t,l in r["turn_logs"].items():
        if "TURN_"+t in r["phase_end_core_pose"] and "core_rot_deg" in l.get("move",{}): R.append(one(r["phase_end_core_pose"],l["move"],t,*H[t],set="AIM3",tour=d.name,hold="c1",cell="aimed" if t in r["aimed_at"] else "record",hand=r["aimed_at"].get(t)))
    for f in sorted(d.glob("SEALED_*__without.json")):
        c=json.loads(f.read_bytes()); R.append(one(c["poses"],c["turn"]["move"],c["tag"],*H[c["tag"]],set="AIM3",tour=d.name,hold="c1",cell="without"))
for d in sorted((D/"out/aim").glob("step?_s?????")):
    for f in sorted(d.glob("SEALED_*__aimed.json")):
        c=json.loads(f.read_bytes()); q=next(r for r in R if r["tour"]==c["tour"] and r["tag"]==c["tag"]); R.append(one(c["poses"],c["turn"]["move"],c["tag"],q["W"],q["face"],q["side"],set="AIM12",tour=c["tour"],hold="c1",cell="aimed",hand=c["hand_deg"]))
pickle.dump(R,open("tab.pkl","wb"))
T=json.load(open("/mnt/c/dev/Rubiknetic_wt_deep_rca/experiments/D66_deep_rca/results/turns.json"))
print(len(R),len(T)); K={(r["set"],r["tour"],r["tag"],r["cell"]):r for r in T}; m=dict(c=0,w=0,b0=0,b1=0,W=0)
for r in R:
    t=K[(r["set"],r["tour"],r["tag"],r["cell"])]
    for a,b in (("c","c0"),("w","w"),("b0","b0"),("b1","b1"),("W","W")): m[a]=max(m[a],np.abs(np.array(t[b])-r[a]).max())
    assert t["q"]==r["q"] and t["side"]==r["side"]
print("largest difference to the author's table",m)
o=[r for r in R if r["hold"]=="c1"]; print(len(o),sum(r["q"]==2 for r in o),{(s,c):sum(r["set"]==s and r["cell"]==c for r in o) for s in ("D10","PR2","PR3","AIM3","AIM12") for c in ("record","aimed","without")})
for q in (2,1,-1):
    a=np.array([r["swing"] for r in o if r["q"]==q]); print("measured swing of B's hand seen from A's hand between the two moments",q,a.mean(0).round(1),np.linalg.norm(a,axis=1).min().round(1),np.linalg.norm(a,axis=1).max().round(1))
print("z of hand = side:",{r["side"]:set() for r in o} and all((r["W"][:,2]@{"+x":[1,0,0],"+y":[0,1,0],"-y":[0,-1,0]}[r["side"]])>.9 for r in o))
