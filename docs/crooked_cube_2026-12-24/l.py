from h import *
T=[r for r in E if r["op"]=="turn"]; rng=np.random.default_rng(4)
def ci(f,X):
    ts=sorted({(r["set"],r["tour"]) for r in X}); a=np.array([[sum((r["w"][:2]**2).sum() for r in X if (r["set"],r["tour"])==t),sum(f(r) for r in X if (r["set"],r["tour"])==t)] for t in ts]); p=a[rng.integers(0,len(ts),(3000,len(ts)))].sum(1); p=p[p[:,0]>0]; return f"{1-a[:,1].sum()/a[:,0].sum():.2f} {np.percentile(1-p[:,1]/p[:,0],[2.5,97.5])}"
b=1.29
for q in(True,False):
  for hold in("c1","straddle"):
    H=[r for r in T if r["half"]==q and r["hold"]==hold]; old=[r for r in H if r["set"]!="PR3"]; nw=[r for r in H if r["set"]=="PR3"]
    slope=[np.polyfit([r["c"][a] for r in H],[r["w"][a] for r in H],1) for a in(0,1)]
    print("==","half" if q else "quarter",hold,len(H),"slopes and constants",np.round(slope,2).tolist())
    print("  straight cube, all: factor -1.29:",ci(lambda r:((r["w"][:2]+b*r["c"][:2])**2).sum(),H),"| largest four of the group:",end=" "); L=sorted(H,key=lambda r:-r["rot"])[:max(4,0)]; print(round(1-sum(((r["w"][:2]+b*r["c"][:2])**2).sum() for r in L)/sum((r["w"][:2]**2).sum() for r in L),2))
    if q: 
        for s in("+x","+y","-y"):
            G=[r for r in H if r["side"]==s]
            if len(G)>2: print("   ",s,len(G),"twist mean",np.mean([r["w"] for r in G],0),"push mean (room)",np.mean([r["WT"][:,:2]@(r["w"][:2]+b*r["c"][:2]) for r in G],0),"push mean (A)",np.mean([r["w"][:2]+b*r["c"][:2] for r in G],0),"sd",np.std([r["w"][:2]+b*r["c"][:2] for r in G],0),"straight:",round(1-sum(((r["w"][:2]+b*r["c"][:2])**2).sum() for r in G)/sum((r["w"][:2]**2).sum() for r in G),2))
    # what explains it, out of sample: crookedness, B against A (encoders), constant per side in the room
    def feats(r,ax,k):
        o=[]; 
        if "c" in k: o.append(r["c"][ax])
        if "b" in k: o.append(r["armB"][ax])
        if "k" in k: o+= [float(r["side"]==s) for s in("+x","+y","-y")]
        return o
    if hold=="c1":
      rm=lambda v,r: r["WT"]@v
      for k in("c","b","k","cb","ck","cbk"):
        res=[]
        for tr,te in((old,nw),(nw,old)):
            e=t=0
            for ax in(0,1):
                sgn=lambda r:1.0
                X=np.array([feats(r,ax,k) for r in tr]); Y=np.array([r["w"][ax] for r in tr]); f=np.linalg.lstsq(X,Y,rcond=None)[0]; p=np.array([feats(r,ax,k) for r in te])@f; y=np.array([r["w"][ax] for r in te]); e+=((y-p)**2).sum(); t+=(y**2).sum(); 
                if tr is old: res.append(np.round(f,2).tolist())
            res.append(round(1-e/t,2))
        print("   explained by",k,"D10+PR2->PR3 and back",res)
