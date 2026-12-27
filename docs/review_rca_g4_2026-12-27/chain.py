import sys; sys.modules["mujoco"]=None
exec(open("fits.py").read().split("def nested")[0].split('print("leave one tour out')[0])
NT=json.load(open(D/"aim_table.json"))["fixed_numbers"] if "D" in globals() else None
from pathlib import Path
D=Path("/mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs"); NT=json.load(open(D/"aim_table.json"))["fixed_numbers"]; F=json.load(open(D/"aim3_fixed.json"))["rows"]
old=np.isin(se,["D10","PR2"]); kept=np.array(NT["kept_through_a_pair"]); P2=np.diag([1.,1,0])
gr=lambda o:o["A_gid"].split(":",1)[1]
dirn=lambda W:"".join("+-"[int(v.sum()<0)]+"xyz"[int(np.argmax(np.abs(v)))] for v in (W[:,2],W[:,1]))
M={n:(fit9(old) if n=="swing9" else ls(XX[n][old],Y[old])) for n in names}
def tw(n,W,qq,side,c,M=M):
    if n=="table":
        f=NT["half_turn" if qq==2 else "quarter_turn"]; return f["slope"]*c[:2]+(W.T@np.array(f["push"][side]))[:2]
    r=[dict(W=W,q=qq,side=side)]; g=np.array([G(r[0])]); ci=np.array([c[:2]])
    if n=="swing9": return (swing_X(r,ci,g,*M[n][0])@M[n][1])[0]
    return (X_of(n,r,ci,g)@M[n])[0]
def goal(n,W,side): # crookedness with no twist in a half turn
    a=np.array([0,0.]); f0=tw(n,W,2,side,a); J=np.array([tw(n,W,2,side,np.eye(2)[i])-f0 for i in range(2)]).T; return -np.linalg.solve(J,f0)
def chain(plan,rq,upto=None,rh="table",N=NT):
    W=START; c=np.zeros(3); k=0; bef=None; out={}; seen=set()
    for o in plan["ops"]:
        if o["op"]=="b_receive": k+=1; bef=(gr(o),W@c)
        elif o["op"]=="a_receive": k+=1; W=np.round(np.array(o["plan"]["chosen"]["R_grasp"],float)); c=W.T@(kept*bef[1]+np.array(NT["added_by_a_pair"].get(f"{bef[0]} > {gr(o)}",[0,0,0])))
        elif o["op"]=="carry": W1=np.round(np.array(o["plan"]["Qc"],float))@W; c=c+np.array(NT["added_by_a_carry"].get(f"{dirn(W)} > {dirn(W1)}",[0,0,0])); W=W1
        else:
            t=f"t{k}"
            while t in seen: t+="+"
            seen.add(t); qq=2 if o["move"][-1]=="2" else -1 if o["move"][-1]=="'" else 1
            out[t]=(c.copy(),W,o["side"],qq); c=c+np.r_[tw(rh if qq==2 else rq,W,qq,o["side"],c),0]
    return out
START=np.array(NT["start_direction_of_the_hand"])
plans={f"d{r['tour']}":json.load(open(D/f"aim3_plans/seq_{r['tour']}.json")) for r in F}
ix={(r["tour"],r["tag"],r["cell"]):r for r in R}
lim=lambda v:v*min(1,1/max(np.linalg.norm(v),1e-9))
print("table's angles reproduced to",max(np.abs(lim(goal("table",c[1],c[2])-c[0][:2])+np.array(f["hand_deg"][:2])).max() for f in F for c in [chain(plans[f"d{f['tour']}"],"table")[f["tag"]]]).round(5))
print("one step, quarter turns: numbers from D10+PR2, mean square miss on the later 73 (and the aimed/recorded all):")
for n in ["table"]+names:
    m=~half&~old; h=half&~old&(cell!="aimed"); e_=[np.sum((R[i]["w"][:2]-tw(n,R[i]["W"],R[i]["q"],R[i]["side"],R[i]["c"]))**2) for i in np.flatnonzero(m)]; eh=[np.sum((R[i]["w"][:2]-tw(n,R[i]["W"],2,R[i]["side"],R[i]["c"]))**2) for i in np.flatnonzero(h)]
    by_={(s,k):round(float(np.mean([x for x,i in zip(e_,np.flatnonzero(m)) if R[i]["side"]==s and R[i]["q"]==k])),2) for s in Si for k in (1,-1) if any(R[i]["side"]==s and R[i]["q"]==k for i in np.flatnonzero(m))}
    print(f"{n:45s} {len(e_)} {np.mean(e_):.3f} half {len(eh)} {np.mean(eh):.3f}",by_)
print("learnt from quarter turns:",{(s,k):int(sum(r["side"]==s and r["q"]==k for r,o in zip(R,old) if o)) for s in Si for k in (1,-1)},"later",{(s,k):int(sum(r["side"]==s and r["q"]==k for r,o in zip(R,old) if not o)) for s in Si for k in (1,-1)})
# judge = twist model fitted on everything, plus the mean leftover of the two flights of the pair
Jall={n:(fit9(A) if n=="swing9" else ls(XX[n],Y)) for n in names}
def table_row(rq,rgoal,judge):
    miss,ms,det,ask=[],[],{},[]
    for f in F:
        T_=f"d{f['tour']}"; wo,wi=ix[(T_,f["tag"],"without")],ix[(T_,f["tag"],"aimed")]; c,W,s,qq=chain(plans[T_],rq)[f["tag"]]
        a=lim(goal(rgoal,W,s)-c[:2]); miss.append(np.sum((c[:2]-wo["c"][:2])**2)); fol=(np.array(wi["c"])-wo["c"])[:2]@-np.array(f["hand_deg"][:2])/np.sum(np.array(f["hand_deg"][:2])**2); fol=np.clip(fol,.6,1.2)
        lef=[x["w"][:2]-tw(judge,W,2,s,x["c"],Jall) for x in (wo,wi)]; z=np.mean([wo["w"][2],wi["w"][2]])
        t=np.r_[tw(judge,W,2,s,np.array(wo["c"][:2])+fol*a,Jall)+np.mean(lef,0),z]; ms.append(np.linalg.norm(t)); det[(T_,f["tag"])]=(a,ms[-1]); ask.append(np.linalg.norm(a))
    return np.array(miss),np.array(ms),det
OUT={}
fl=np.array([ix[(f"d{f['tour']}",f["tag"],"aimed")]["rot"] for f in F]); tt=np.array([f["tour"] for f in F])
for judge in ("swing9","free answer 2x2 + push side,direction"):
    base=None
    for rq,rg in (("table","table"),("swing7","table"),("swing9","table"),("push20 (side and direction)","table"),("free answer 2x2 + push side,direction","table"),("swing9","swing9"),("free answer 2x2 + push side,direction","free answer 2x2 + push side,direction")):
        a,m,det=table_row(rq,rg,judge); OUT[(judge,rq,rg)]=m
        if base is None: base=m
        d=[]; u=np.unique(tt); g=np.random.default_rng(5)
        for _ in range(3000): i=np.concatenate([np.flatnonzero(tt==x) for x in g.choice(u,10)]); d.append((m[i]**2).mean()-(base[i]**2).mean())
        print("judge",judge[:6],"| quarter rule",rq[:9],"goal",rg[:6],"| whole miss",a.mean().round(2),"| twist mean square",(m**2).mean().round(2),"change",np.quantile(d,[.025,.975]).round(2),"turns better",int((m<base-1e-9).sum()),"| t16",det[("d887114","t16")][1].round(2),"largest three",np.sort(m)[-3:].round(2))
pickle.dump((OUT,fl,tt),open("newangle.pkl","wb"))
# 887114
T_="d887114"; wo=ix[(T_,"t16","without")]; f=next(f for f in F if f["tour"]==887114 and f["tag"]=="t16"); W=wo["W"]
print("887114 t16: asked",(-np.array(f["hand_deg"][:2])).round(2),"size",np.linalg.norm(f["hand_deg"]).round(2),"true place without",wo["c"].round(2),"with",ix[(T_,"t16","aimed")]["c"].round(2))
for n in ("table","swing9","free answer 2x2 + push side,direction"):
    g=goal(n,W,wo["side"]) ; print("  goal by",n[:6],g.round(2),"needed",(g-wo["c"][:2]).round(2),np.linalg.norm(g-wo["c"][:2]).round(2),"cut to 1.0:",lim(g-wo["c"][:2]).round(2))
ch={n:chain(plans[T_],n) for n in ("table","swing9","free answer 2x2 + push side,direction")}
for t in ch["table"]:
    cells=[c for c in ("record","without") if (T_,t,c) in ix]; r=ix[(T_,t,cells[-1])]
    print("  ",t,r["face"],r["side"],"true place before",r["c"].round(2),"| foretold place",{n[:6]:ch[n][t][0][:2].round(2) for n in ch},"| twist",r["w"].round(2),"| told from the true place",{n[:6]:tw(n,r["W"],r["q"],r["side"],r["c"]).round(2) for n in ch})
