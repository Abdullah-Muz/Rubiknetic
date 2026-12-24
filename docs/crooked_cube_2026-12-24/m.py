from h import *
rng=np.random.default_rng(8)
P2=np.diag([1.,1.,0])
def fitw(rows,use):
    """twist in the room = -beta c + gamma (B against A) + constant per side; only across A's approach"""
    X=[];Y=[]; S=("+x","+y","-y")
    for r in rows:
        W=r["WT"]; c,b,w=W@P2@r["c"],W@P2@r["armB"],W@P2@r["w"]; n=abs(W[:,2])<.5
        for ax in range(3):
            if n[ax]: X.append([c[ax] if "c" in use else 0,b[ax] if "b" in use else 0,*[float(r["side"]==s and a==ax) if "k" in use else 0 for s in S for a in range(3)]]); Y.append(w[ax])
    f=np.linalg.lstsq(np.array(X),np.array(Y),rcond=None)[0]; return f[0],f[1],{s:f[2+3*i:5+3*i] for i,s in enumerate(S)}
def pred(r,F,c=None): W=r["WT"]; return F[0]*(P2@(r["c"] if c is None else c))+F[1]*(P2@r["armB"])+P2@W.T@F[2][r["side"]]
def ex(te,g):
    ts=sorted({r["tour"] for r in te}); a=np.array([[sum((r["w"][:2]**2).sum() for r in te if r["tour"]==t),sum((g(r)[:2]**2).sum() for r in te if r["tour"]==t)] for t in ts]); p=a[rng.integers(0,len(ts),(3000,len(ts)))].sum(1); p=p[p[:,0]>0]; return f"{1-a[:,1].sum()/a[:,0].sum():.2f} {np.percentile(1-p[:,1]/p[:,0],[2.5,97.5])}"
for hold in("c1",):
    seq=addT(build(hold)); sets={"D10+PR2":[x for x in seq if x[1]["set"]!="PR3"],"PR3":[x for x in seq if x[1]["set"]=="PR3"]}
    for a,b in(("D10+PR2","PR3"),("PR3","D10+PR2")):
        tr,te=sets[a],sets[b]; h=lambda s,q=True:[r for t,r in s if t=="turn" and r["half"]==q]
        print("== found on",a,"tested on",b,"half turns",len(h(te)))
        for use in("c","k","ck","cb","cbk"):
            F=fitw(h(tr),use); print("  twist explained by",use,ex(h(te),lambda r:r["w"]-pred(r,F)),"beta %.2f gamma %.2f"%F[:2])
        F=fitw(h(tr),"ck"); Fq=fitw(h(tr,False),"ck"); print("   push per side in the room",{s:v.round(2) for s,v in F[2].items()})
        # dead reckoning with what the controller may know: hands from the encoders, constants, turns by the rule; the start unknown
        M=model(tr,True)
        for hands in(True,False):
            MM=M if hands else model(tr,False); f,C,Gc=MM; key=None; est=[]
            for t,r in te:
                k=(r["set"],r["tour"])
                if k!=key: key=k; c=np.zeros(3)
                if t=="pair": c=r["W"].T@(f*(r["W"]@(r["Tm"]@c))+C.get((r["frm"],r["to"]),0*f))+(r[HN] if hands else 0)
                elif t=="turn": est.append((r,c.copy())); c=c+pred(r,F if r["half"] else Fq,c)
                else: c=c+Gc.get(("carry",r["kc"]),0*f)
            D={id(r):c for r,c in est}
            x=np.array([r["c"] for r,_ in est]); y=np.array([c for _,c in est]); print("   known by reckoning, hands' motion","used" if hands else "not used",": explains of the crookedness %.2f"%(1-((x-y)**2).sum()/(x**2).sum()),"x,y %.2f"%(1-((x-y)[:,:2]**2).sum()/(x[:,:2]**2).sum()))
            be=F[0]
            print("     cube made straight as far as known: half turns' twist gone",ex(h(te),lambda r:r["w"]-be*(P2@D[id(r)])))
            print("     cube turned so that the expected twist is zero:",ex(h(te),lambda r:r["w"]-pred(r,F,D[id(r)])))
        print("     only a fixed turn per side, nothing else known:",ex(h(te),lambda r:r["w"]-P2@r["WT"].T@fitw(h(tr),"k")[2][r["side"]]))
        q=h(te,False); print("     quarter turns: straight",ex(q,lambda r:r["w"]-Fq[0]*(P2@r["c"])),"expected twist zero, by reckoning",ex(q,lambda r:r["w"]-pred(r,Fq,D[id(r)])))
