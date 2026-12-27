import sys; sys.modules["mujoco"]=None
# own fits on own table. w = twist (2 parts across the approach). All rules linear in their parameters for a fixed swing angle, so plain least squares + a grid over the two angles.
import pickle,json,subprocess,numpy as np
from pathlib import Path
R=[r for r in pickle.load(open("tab.pkl","rb")) if r["hold"]=="c1"]
Si=("+x","+y","-y"); AX={"+x":(1,2),"+y":(0,2),"-y":(0,2)}
tour=np.array([r["tour"] for r in R]); q=np.array([r["q"] for r in R]); half=q==2; TT=sorted(set(tour)); se=np.array([r["set"] for r in R]); cell=np.array([r["cell"] for r in R])
Y=np.array([r["w"][:2] for r in R]); C=np.array([r["c"][:2] for r in R])
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s],[s,c]])
def G(r):  # 2x6: side axis (room, 2 numbers per side) seen in the hand
    g=np.zeros((2,6)); i=Si.index(r["side"]); 
    for j,a in enumerate(AX[r["side"]]): g[:,2*i+j]=r["W"].T[:2,a]
    return g
GG=np.array([G(r) for r in R])
def swing_X(rs,c,g,th,tq):
    out=[]
    for r,ci,gi in zip(rs,c,g):
        S=Rz(-np.sign(r["q"])*np.radians(th if abs(r["q"])==2 else tq))-np.eye(2); out.append(np.c_[S@ci,-S@gi])
    return np.array(out)     # share, share*axis
def X_of(name,rs=R,c=C,g=GG):
    n=len(rs); h=np.array([abs(r["q"])==2 for r in rs]); s=np.array([r["q"] for r in rs])
    c1=c[:,:,None]; z=lambda m,x: x*m[:,None,None]
    if name=="crooked": return c1
    if name=="push7": return np.concatenate([c1,g],2)
    if name=="push14 (table: half and quarter apart)": return np.concatenate([z(h,c1),z(h,g),z(~h,c1),z(~h,g)],2)
    if name=="push20 (side and direction)": return np.concatenate([z(h,c1),z(h,g),z(~h,c1),z(s==1,g),z(s==-1,g)],2)
    if name=="free answer 2x2 + push side,direction": 
        J=np.einsum("ab,nb->na",np.array([[0,-1],[1,0]]),c)[:,:,None]; sg=np.where(s==-1,-1,1)
        return np.concatenate([z(h,c1),z(h,J),z(h,g),z(~h,c1),J*((~h)*sg)[:,None,None],z(s==1,g),z(s==-1,g)],2)
    if name=="swing7": return swing_X(rs,c,g,180,90)
def ls(X,y): return np.linalg.lstsq(X.reshape(-1,X.shape[2]),y.ravel(),rcond=None)[0]
GRID=[(a,b) for a in range(100,186,8) for b in range(50,116,6)]
XS={ab:swing_X(R,C,GG,*ab) for ab in GRID}
def fit9(i):
    best=None
    for ab in GRID:
        X=XS[ab][i]; b=ls(X,Y[i]); e=((Y[i]-X@b)**2).sum()
        if best is None or e<best[0]: best=(e,ab,b)
    return best[1:]
N=["crooked","push7","push14 (table: half and quarter apart)","push20 (side and direction)","free answer 2x2 + push side,direction","swing7"]; XX={n:X_of(n) for n in N}
def pred(name,tr,te):
    if name=="swing9": ab,b=fit9(tr); return XS[ab][te]@b
    return XX[name][te]@ls(XX[name][tr],Y[tr])
names=N+["swing9"]
def loto(name,idx=None):
    P=np.full_like(Y,np.nan); idx=np.ones(len(R),bool) if idx is None else idx
    for t in TT:
        te=idx&(tour==t); tr=idx&(tour!=t)
        if te.any(): P[te]=pred(name,tr,te)
    return P
ex=lambda P,m: 1-((Y[m]-P[m])**2).sum()/(Y[m]**2).sum()
A=np.ones(len(R),bool); PR={}
print("leave one tour out, fitted on all 205:                         half quarter all")
for n in names:
    PR[n]=loto(n); print(f"{n:45s}",*(round(ex(PR[n],m),3) for m in (half,~half,A)))
print("fitted on halves only / quarters only"); 
for n in ("crooked","push7","push20 (side and direction)","swing7"): print(f"{n:45s}",round(ex(loto(n,half),half),3),round(ex(loto(n,~half),~half),3))
ab,b=fit9(A); print("all fit 9:",ab,"share",b[0].round(3),"axes",dict(zip(Si,(b[1:]/b[0]).reshape(3,2).round(2).tolist())))
# tour bootstrap of the difference (predictions fixed)
rng=np.random.default_rng(1); by=[np.flatnonzero(tour==t) for t in TT]
e={n:((Y-PR[n])**2).sum(1) for n in names}; s2=(Y**2).sum(1)
def boot(a,b_,m):
    d=[]
    for _ in range(3000):
        i=np.concatenate([by[j] for j in rng.integers(0,len(by),len(by))]); i=i[m[i]]; d.append((e[b_][i].sum()-e[a][i].sum())/s2[i].sum())
    return np.quantile(d,[.025,.5,.975]).round(2)
for a,b_ in (("swing9","push14 (table: half and quarter apart)"),("swing7","push14 (table: half and quarter apart)"),("swing7","push20 (side and direction)"),("swing9","push20 (side and direction)"),("swing9","swing7")): print("gain in share explained",a,"over",b_,"half",boot(a,b_,half),"quarter",boot(a,b_,~half),"all",boot(a,b_,A))
# form chosen inside: every tour foretold by the form that wins among the other tours
def nested(cands):
    P=np.zeros_like(Y); ch=[]
    for t in TT:
        o=[u for u in TT if u!=t]; sc={}
        for n in cands:
            s=0
            for u in o: tr=(tour!=t)&(tour!=u); te=tour==u; s+=((Y[te]-pred(n,tr,te))**2).sum()
            sc[n]=s
        w=min(sc,key=sc.get); ch.append(w); P[tour==t]=pred(w,tour!=t,tour==t)
    return P,{c:ch.count(c) for c in set(ch)}
P,ch=nested(N); print("form chosen inside each fold (without swing9):",round(ex(P,half),3),round(ex(P,~half),3),round(ex(P,A),3),ch)
# time order
old=np.isin(se,["D10","PR2"]); pr3=se=="PR3"; aim=np.isin(se,["AIM3","AIM12"])
print("numbers from D10+PR2 (",old.sum(),"turns ) -> later: half quarter all | PR3 | aiming | aiming, recorded flights only")
for n in names:
    P=np.zeros_like(Y); P[~old]=pred(n,old,~old); print(f"{n:45s}",*(round(ex(P,m),2) for m in (half&~old,~half&~old,~old,pr3,aim,aim&(cell!="aimed"))))
print("fit9 on D10+PR2:",fit9(old)[0],"share",fit9(old)[1][0].round(2)); np.save("e.npy",np.array([e[n] for n in names]))
# P-233
raw=json.loads(subprocess.run(["git","--no-optional-locks","-c","safe.directory=*","-C","/mnt/c/dev/Rubiknetic","show","25e26a93:experiments/D62_g4_repairs/results/straight_cube_reading_2026-12-24.json"],capture_output=True,check=True).stdout)["turns"]
ST={"control":1,"half":.5,"c5_sq":0,"minus_half":-.5,"mirror":-1}; acc={n:[0,0] for n in names}; exact={n:[0,0] for n in names}
for k,v in raw.items():
    t,tg=k.split("_"); i=next(i for i,r in enumerate(R) if r["tour"]==t and r["tag"]==tg and r["cell"]=="record"); r=R[i]
    x=np.array(list(ST.values())); y=np.array([v["twist"][s][:2] for s in ST]); sl=np.polyfit(x,y,1)[0]; z=complex(*sl)/complex(*C[i])*(-1 if r["q"]!=-1 else 1)
    a=np.degrees(np.angle(complex(*sl)/complex(*C[i])))%360; th=(2*(a-90) if r["q"]!=-1 else 2*(a-90)); 
    # (exp(-i s th)-1): angle = 180+(90-th/2) for q>0 -> th=2*(270-a); for q=-1 angle = 90+th/2
    th=2*(270-a) if r["q"]!=-1 else 2*(a-90); print(k,r["face"],r["side"],"answer",round(a),"deg, size",round(abs(z),2),"-> swing",round(th),"share",round(abs(z)/(2*np.sin(np.radians(th/2))),2),"offset at c=0",y[2].round(2))
    for n in names:
        rs=[r]*4; c=np.array([ST[s]*C[i] for s in list(ST)[1:]]); g=np.repeat(GG[i:i+1],4,0); tr=tour!=t
        if n=="swing9": ab_,b_=fit9(tr); p=swing_X(rs,c,g,*ab_)@b_
        else: p=X_of(n,rs,c,g)@ls(XX[n][tr],Y[tr])
        acc[n][0]+=((y[1:]-p)**2).sum(); acc[n][1]+=(y[1:]**2).sum(); exact[n][0]+=((y[1:]-p)**2).sum()*(r["q"]!=2); exact[n][1]+=(y[1:]**2).sum()*(r["q"]!=2)
print("20 states set by hand, explained:",{n:(round(1-a/b_,2),"quarter turn only",round(1-exact[n][0]/exact[n][1],2)) for n,(a,b_) in acc.items()})
