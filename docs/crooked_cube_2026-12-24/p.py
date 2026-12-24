from h import *
rng=np.random.default_rng(6)
T=[r for r in E if r["op"]=="turn"]; cr_=lambda r:r["WT"]@r["c"]
for hold in("c1","straddle"):
    H=[r for r in T if r["hold"]==hold]; tot=sum((r["c"]**2).sum() for r in H); print("==",hold,len(H))
    for s in("+x","+y","-y"):
        X=np.array([cr_(r) for r in H if r["side"]==s])
        if len(X): print("  side",s,len(X),"mean in the room",X.mean(0),"sd",X.std(0),"rms",round(float(np.sqrt((X**2).sum(1).mean())),2))
    def off(tr,te,key):
        g=defaultdict(list); [g[key(r)].append(cr_(r)) for r in tr]; m={k:np.mean(v,0) for k,v in g.items() if len(v)>=3}; ts=sorted({(r["set"],r["tour"]) for r in te}); a=np.array([[sum((r["c"]**2).sum() for r in te if (r["set"],r["tour"])==t),sum(((cr_(r)-m.get(key(r),0))**2).sum() for r in te if (r["set"],r["tour"])==t)] for t in ts]); p=a[rng.integers(0,len(ts),(2000,len(ts)))].sum(1); return f"{1-a[:,1].sum()/a[:,0].sum():.2f} {np.percentile(1-p[:,1]/p[:,0],[2.5,97.5])}"
    first={}
    for n,key in(("side",lambda r:r["side"]),("side, straight after a carry or not",lambda r:(r["side"],r["i"]>0 and r["kprev"])),("side and number of turns before",lambda r:(r["side"],min(r["n"],3)))):
        for r in E:
            pass
        prev=None
        for r in E:
            if r["op"]=="turn": r["kprev"]=prev is not None and prev["op"]=="carry"
            prev=r
        if hold=="c1": o=[r for r in H if r["set"]!="PR3"]; w=[r for r in H if r["set"]=="PR3"]; print("  constant per",n,": inside",off(H,H,key),"| D10+PR2 on PR3",off(o,w,key),"| PR3 on D10+PR2",off(w,o,key))
        else: print("  constant per",n,": inside",off(H,H,key))
    for a,b in((1,1),(2,3),(4,9)): X=[r for r in H if a<=r["n"]<=b]; print("  turn number",a,b,len(X),"rms",round(float(np.sqrt(np.mean([(r["c"]**2).sum() for r in X]))),2))
# growth of the size per step
for hold in("c1","straddle"):
    acc=defaultdict(list)
    for r in E:
        if r["hold"]!=hold: continue
        if r["op"]=="turn": acc["turn, half" if r["half"] else "turn, quarter"].append(((r["c"]**2).sum(),(r["end"]**2).sum(),((r["end"]-r["c"])**2).sum()))
        if r["op"]=="carry": acc["carry"].append(((r["c0"]**2).sum(),(r["c1"]**2).sum(),((r["c1"]-r["c0"])**2).sum()))
    for p in allpairs(hold): acc["pair of handoffs"].append(((p["s"]**2).sum(),(p["e"]**2).sum(),((p["e"]-p["s"])**2).sum()))
    print("==",hold); [print("  ",k,len(v),"rms before %.2f after %.2f changed by %.2f"%tuple(np.sqrt(np.mean(v,0)))) for k,v in acc.items()]
# share of a perfect press for other factors
H=[r for r in T if r["half"] and r["hold"]=="c1" and r["set"]!="D10"]; RE={"+x":(1,),"+y":(0,1),"-y":(0,1)}
for b in(.8,1.,1.29,1.5):
    f=lambda r,ax:r["w"]+b*np.array([r["c"][a] if a in ax else 0 for a in range(3)]); t=sum((r["w"]**2).sum() for r in H); print("factor",b,"straight, all axes %.2f; axes P reaches %.2f"%(1-sum((f(r,(0,1))**2).sum() for r in H)/t,1-sum((f(r,RE[r["side"]])**2).sum() for r in H)/t))
