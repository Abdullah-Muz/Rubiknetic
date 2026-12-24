from lib import *
from g import allpairs
import math
def about(a,t):
    a=np.array(a,float); n=np.linalg.norm(a); 
    if n<1e-15 or abs(t)<1e-15: return np.eye(3)
    x,y,z=a/n; K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
NORMAL={"U":(0,0,1),"D":(0,0,-1),"R":(1,0,0),"L":(-1,0,0),"F":(0,-1,0),"B":(0,1,0)}
ANG=lambda m:{"":-90.,"2":-180.,"'":90.}[m[1:]]
forced=lambda b,c,a:rv(about(b,a)@about(c,-a))
E=events()
from world import worlds
WD=worlds()
fl=lambda W:"".join("+-"[int(v.sum()<0)]+"xyz"[int(np.argmax(abs(v)))] for v in (W[:,2],W[:,1]))
from world import at_ops
AO=at_ops()
for r in E:
    if r["op"] in("turn","carry"):
        w=AO[r["set"],r["tour"],r["i"]]; r["WT"]=w[0]; r["kc"]=fl(w[0])+">"+fl(w[1])
cur=None
for r in E:
    k=(r["set"],r["tour"])
    if k!=cur: cur=k; W=None
    if r["op"] in("a_receive","b_receive"): W=WD[(*k,r["k"])][0]
    r["W0"]=W
def build(hold):
    PP={(p["set"],p["tour"],p["k"]):p for p in allpairs(hold)}; seq=[]
    for r in E:
        if r["hold"]!=hold: continue
        if r["op"]=="a_receive":
            p=PP.get((r["set"],r["tour"],r["k"])); 
            if p: seq.append(("pair",p))
        elif r["op"] in("turn","carry"): seq.append((r["op"],r))
    return seq
HN="hands moved against each other between the two double grips"
def model(seq,hands):
    """fit: inherited factor per axis of the room and constant per kind of pair"""
    P=[p for t,p in seq if t=="pair"]; kinds=sorted({(p["frm"],p["to"]) for p in P}); f=np.zeros(3); C={k:np.zeros(3) for k in kinds}
    for ax in range(3):
        X=np.array([[(p["W"]@p["s"])[ax],*[float((p["frm"],p["to"])==k) for k in kinds]] for p in P]); Y=np.array([(p["W"]@(p["e"]-(p[HN] if hands else 0)))[ax] for p in P])
        b=np.linalg.lstsq(X,Y,rcond=None)[0]; f[ax]=b[0]
        for k,x in zip(kinds,b[1:]): C[k][ax]=x
    g=defaultdict(list)
    for t,r in seq:
        if t=="turn": g["turn",r["side"],r["move"][1:]].append(r["WT"]@(r["end"]-r["c"]))
        if t=="carry": g["carry",r["kc"]].append(r["c1"]-r["c0"])
    return f,C,{k:np.mean(v,0) for k,v in g.items() if len(v)>=3}
def run(seq,M,pair=False,hands=False,turn=False,carry=False,ideal=False,full=None):
    f,C,G=M; key=None; out=[]
    for t,r in seq:
        k=(r["set"],r["tour"])
        if k!=key: key=k; d=np.zeros(3)
        if t=="pair":
            Tm=r["Tm"]; d=r["W"].T@(f*(r["W"]@(Tm@d)))
            if ideal: d=d-(r["e"]-r["W"].T@(f*(r["W"]@r["s"])))
            if hands: d=d-r[HN]
            if pair: d=d-r["W"].T@C.get((r["frm"],r["to"]),np.zeros(3))
        elif t=="turn":
            out.append((r,d.copy()))
            if turn: d=d-r["WT"].T@G.get(("turn",r["side"],r["move"][1:]),np.zeros(3))
        elif carry: d=d-G.get(("carry",r["kc"]),0)
    return out
# transport matrix per pair
RR={(r["set"],r["tour"],r["k"]):r for r in E if r["op"] in("a_receive","b_receive")}
def addT(seq):
    for t,p in seq:
        if t=="pair": k=(p["set"],p["tour"]); p["Tm"]=RR[(*k,p["k"])]["Q"]@RR[(*k,p["k"]-1)]["Q"]
    return seq
# fitted rule of the project (tilt, crookedness, two constants), per axis x and y
def terms(r,ax,d=None):
    A0,B0=r["R"],r["RB"]; c=A0@np.array(NORMAL[r["move"][0]],float); b=-(A0@B0.T)[:,2]; w=r["c"]; a=np.radians(ANG(r["move"])); z=np.array([0,0,1.])
    if d is not None: n=np.linalg.norm(d); c=about(d,np.radians(n))@c; w=w+d
    u=[forced(about([0,1,0],np.radians(1))@z,z,a)[ax],forced(about([1,0,0],np.radians(1))@z,z,a)[ax]]
    return np.array([forced(b,c,a)[ax],-w[ax],*u])
def rule(rows): return [np.linalg.lstsq(np.array([terms(r,ax) for r in rows]),np.array([r["w"][ax] for r in rows]),rcond=None)[0] for ax in (0,1)]
def after(r,d,beta):
    v=r["w"].copy()
    for ax in (0,1): v[ax]+=(terms(r,ax,d)-terms(r,ax))@beta[ax]
    return v
if __name__=="__main__":
    T=[r for r in E if r["op"]=="turn"]; rng=np.random.default_rng(11)
    for hold in("c1","straddle"):
        seq=addT(build(hold)); old=[x for x in seq if x[1]["set"]!="PR3"]; te=[x for x in seq if x[1]["set"]=="PR3"] if hold=="c1" else seq
        beta=rule([r for r in T if r["set"]!="PR3"]) if hold=="c1" else rule(T)
        M0,M1=model(old,False),model(old,True); print("==",hold,"factors in the room",M0[0]); 
        if hold=="c1":
            for k in M0[1]: print("   constant per pair of handoffs, room axes",k,"D10+PR2",M0[1][k],"PR3",model(te,False)[1].get(k))
        for n,M,kw in (("constant per pair",M0,dict(pair=True)),("constant per pair, turn and carry",M0,dict(pair=True,turn=True,carry=True)),("what the encoders see (hands)",M0,dict(hands=True)),("encoders and constants per pair",M1,dict(hands=True,pair=True)),("encoders and all constants",M1,dict(hands=True,pair=True,turn=True,carry=True)),("everything that handoffs add",M0,dict(ideal=True))):
            X=run(te,M,**kw); tours=sorted({(r["set"],r["tour"]) for r,_ in X}); idx=rng.integers(0,len(tours),(3000,len(tours)))
            def gone(num,sel):
                a=np.array([[sum(num(r,None) for r,d in X if sel(r) and (r["set"],r["tour"])==t),sum(num(r,d) for r,d in X if sel(r) and (r["set"],r["tour"])==t)] for t in tours]); p=a[idx].sum(1); ok=p[:,0]>0; lo,hi=np.percentile(1-p[ok,1]/p[ok,0],[2.5,97.5]); return f"{1-a[:,1].sum()/a[:,0].sum():5.2f} [{lo:5.2f},{hi:5.2f}]"
            cq=lambda r,d:float(((r["c"]+(0 if d is None else d))**2).sum()); cxy=lambda r,d:float(((r["c"]+(0 if d is None else d))[:2]**2).sum())
            tw=lambda r,d:float((r["w"]**2).sum()) if d is None else float((after(r,d,beta)**2).sum())
            print(f"{n:36s} crookedness {gone(cq,lambda r:1)} | x,y only {gone(cxy,lambda r:1)} | x,y half turns {gone(cxy,lambda r:r['half'])} | half turns' twist, rule {gone(tw,lambda r:r['half'])} | quarter {gone(tw,lambda r:not r['half'])}")
        allz=[( r,-r["c"]) for t,r in te if t=="turn"]; a=sum((r["w"]**2).sum() for r,_ in allz if r["half"]); b=sum((after(r,d,beta)**2).sum() for r,d in allz if r["half"]); print("   perfectly straight cube, rule: half turns' twist gone %.2f"%(1-b/a), "of",sum(r["half"] for r,_ in allz))
