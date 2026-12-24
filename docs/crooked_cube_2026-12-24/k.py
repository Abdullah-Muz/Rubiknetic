from h import *
import json
R=json.load(open("reading.json"))["turns"]; T={(r["tour"],r["tag"]):r for r in E if r["op"]=="turn"}
rows=[]
for k,t in R.items():
    r=T[tuple(k.split("_"))]; part,push=np.array(t["fit"]["crooked_part"]),np.array(t["fit"]["push"]); rows.append((r,part,push)); print(k,r["side"],r["move"],"crooked",r["c"],"its part of the twist",part,"push",push,"record",r["w"],"part/crooked x,y",(part/r["c"])[:2])
for sel,n in((lambda r:r["half"],"half"),(lambda r:not r["half"],"quarter")):
    X=np.array([r["c"][:2] for r,p,_ in rows if sel(r)]); Y=np.array([p[:2] for r,p,_ in rows if sel(r)]); 
    b=[(X[:,a]@Y[:,a])/(X[:,a]@X[:,a]) for a in(0,1)]; J=np.linalg.lstsq(X,Y,rcond=None)[0].T; print(n,"factor per axis",np.round(b,2),"left",1-((Y-X*b)**2).sum()/(Y**2).sum(),"full matrix",J.round(2).tolist())
    if n=="half": BETA=np.array(b); one=float((X*Y).sum()/(X**2).sum()); print("one factor",round(one,2),"explained",1-((Y-one*X)**2).sum()/(Y**2).sum())
rng=np.random.default_rng(1); H=[r for r in T.values() if r["half"]]
for hold in("c1","straddle"):
    seq=addT(build(hold)); old=[x for x in seq if x[1]["set"]!="PR3"]; te=[x for x in seq if x[1]["set"]=="PR3"] if hold=="c1" else seq; M0,M1=model(old,False),model(old,True)
    tests=[("PR3, found on D10+PR2",M0,M1,te)]+([("D10+PR2, found on PR3",model(te,False),model(te,True),old)] if hold=="c1" else [])
    for nm,m0,m1,data in tests:
        for n,M,kw in (("constant per pair",m0,dict(pair=True)),("encoders (hands)",m0,dict(hands=True)),("both",m1,dict(hands=True,pair=True)),("straight cube",None,None)):
            X=run(data,M,**kw) if M else [(r,-r["c"]) for t,r in data if t=="turn"]
            tours=sorted({r["tour"] for r,_ in X}); ix=rng.integers(0,len(tours),(3000,len(tours))); o=[]
            for b in (BETA,np.array([one,one])):
                w2=lambda r,d:float((r["w"]**2).sum()) if d is None else float(((r["w"]+np.array([*(b*d[:2]),0]))**2).sum())
                a=np.array([[sum(w2(r,None) for r,d in X if r["half"] and r["tour"]==t),sum(w2(r,d) for r,d in X if r["half"] and r["tour"]==t)] for t in tours]); p=a[ix].sum(1); p=p[p[:,0]>0]; o.append(f"{1-a[:,1].sum()/a[:,0].sum():.2f} {np.percentile(1-p[:,1]/p[:,0],[2.5,97.5])}")
            c=1-sum(((r['c']+d)**2).sum() for r,d in X)/sum((r['c']**2).sum() for r,d in X); print(hold,nm,n,"crookedness gone %.2f"%c,"| half turns' twist gone with P-233's factors, two:",o[0],"one:",o[1])
# correlation of twist with crookedness over all half turns
for hold in("c1","straddle"):
    X=np.array([r["c"][:2] for r in H if r["hold"]==hold]); Y=np.array([r["w"][:2] for r in H if r["hold"]==hold]); print(hold,"half turns",len(X),"slope of twist on crookedness x,y",[round(float(np.polyfit(X[:,a],Y[:,a],1)[0]),2) for a in(0,1)],"corr",[round(float(np.corrcoef(X[:,a],Y[:,a])[0,1]),2) for a in(0,1)])
