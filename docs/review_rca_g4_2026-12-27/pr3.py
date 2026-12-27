import sys; sys.modules["mujoco"]=None
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open("abc.py").read().split("nt=tt!=887114\nfor n,x")[0])
# second set: the half turns of PR3 as recorded (no angle flown); what each table would have asked and the twist reckoned then. Numbers from D10+PR2 only.
pr=[i for i,r in enumerate(R) if r["set"]=="PR3" and r["q"]==2 and r["cell"]=="record"]; PL={}
for i in pr:
    t=R[i]["tour"]
    if t not in PL: PL[t]=json.loads((M_:=Path("/mnt/c/dev/Rubiknetic")/"experiments"/json.load(open(f"/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results/PR3/{t}.json"))["plan"].split("experiments/")[-1]).read_bytes())
def reach(plan): # half turns with a receive of arm A before them and no carry between
    k=0; ok=False; o_=set(); seen=set()
    for o in plan["ops"]:
        if o["op"].endswith("receive"): k+=1; ok=o["op"]=="a_receive"
        elif o["op"]=="carry": ok=False
        else:
            t=f"t{k}"
            while t in seen: t+="+"
            seen.add(t); (o_.add(t) if ok and o["move"][-1]=="2" else None)
    return o_
use=[i for i in pr if R[i]["tag"] in reach(PL[R[i]["tour"]])]; print("PR3 half turns",len(pr),"could be aimed",len(use))
rec=np.array([R[i]["rot"] for i in use]); tp=np.array([R[i]["tour"] for i in use]); res={}
for n,(rq,rg) in {"table":("table","table"),"swing7":("swing7","table"),"swing9":("swing9","table"),"push20":("push20 (side and direction)","table"),"free":(FR,"table"),"swing9 own goal":("swing9","swing9"),"free own goal":(FR,FR)}.items():
    x,ms=[],[]
    for i in use:
        c,W,s,_=chain(PL[R[i]["tour"]],rq)[R[i]["tag"]]; a=lim(goal(rg,W,s)-c[:2]); c0=R[i]["c"][:2]; ms.append(np.sum((c[:2]-c0)**2)); w=R[i]["w"].copy(); w[:2]+=tw("swing9",W,2,s,c0+.93*a,Jall)-tw("swing9",W,2,s,c0,Jall); x.append(np.linalg.norm(w))
    res[n]=np.array(x); print(f"{n:16s} forecast miss {np.mean(ms):.2f} | twist mean square {np.mean(res[n]**2):.2f} (recorded {np.mean(rec**2):.2f}) | largest {np.sort(x)[-3:].round(2)} (recorded {np.sort(rec)[-3:].round(2)}) | better than the table {int((res[n]<res['table']-1e-9).sum())} worse {int((res[n]>res['table']+1e-9).sum())}")
print("\nboth sets together, tours resampled:")
km={"table":"A today's table (flown)","swing7":"new: swing7, goal of the table","swing9":"new: swing9, goal of the table","free":[k for k in V if k.startswith("new: free answer")][0],"swing9 own goal":"new: swing9, own goal","free own goal":"new: free, own goal"}
ta=np.r_[tt.astype(str),tp]; ua=np.unique(ta); g=np.random.default_rng(12); J2=[np.concatenate([np.flatnonzero(ta==x) for x in g.choice(ua,len(ua))]) for _ in range(1500)]; b0=None
def show(tag,x,JJ,b0,l):
    B=np.array([three(p(x[j])) for j in JJ]); pt=three(p(x)); s=f"{tag:18s} {l} p {p(x):.4f} "+" | ".join(f"{nm} {pt[k]:.2f} ({np.quantile(B[:,k],.1):.2f}-{np.quantile(B[:,k],.9):.2f})" for k,nm in enumerate(("round","run","both","both+rest")))
    print(s,"" if b0 is None else f"| minus A, both {np.quantile(B[:,2]-b0[:,2],[.1,.5,.9]).round(2)}"); return B
for lab,keepi in (("all",np.ones(len(ta),bool)),("without 887114",ta!="887114")):
    b0=None
    for n,k in km.items():
        x=np.r_[V[k],res[n]]; JJ=[j[keepi[j]] for j in J2]; B=np.array([three(p(x[j])) for j in JJ]); pt=three(p(x[keepi])); 
        print(f"{lab:15s} {n:16s} ms {np.mean(x[keepi]**2):.2f} p {p(x[keepi]):.4f} "+" | ".join(f"{nm} {pt[q]:.2f} ({np.quantile(B[:,q],.1):.2f}-{np.quantile(B[:,q],.9):.2f})" for q,nm in enumerate(("round","run","both","both+rest")))+("" if b0 is None else f" | minus A, both {np.quantile(B[:,2]-b0[:,2],[.1,.5,.9]).round(2)}")); b0=B if b0 is None else b0
# way of counting that needs no curve: author's nearest leftovers replaced by drawing leftover vectors
