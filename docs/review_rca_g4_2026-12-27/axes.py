import sys; sys.modules["mujoco"]=None
import io,contextlib
src=open("fits.py").read().split("names=N+")[0]; exec(src)
from scipy.optimize import least_squares
kinds=[(s,k) for s in Si for k in (2,1,-1) if any(r["side"]==s and r["q"]==k for r in R)]
def free(i):
    out={}
    for hq in (True,False):
        m=i[half[i]==hq]; X=XX["free answer 2x2 + push side,direction"][m]; b=ls(X,Y[m]); 
        if hq: a,j=b[0],b[1]; M=np.array([[a,-j],[j,a]]); out["half"]=(np.degrees(np.angle(complex(a,j)))%360,abs(complex(a,j)));  P={(s,2):b[2+2*k:4+2*k] for k,s in enumerate(Si)}; MM={2:M}
        else:
            a,j=b[8],b[9]; out["quarter"]=(np.degrees(np.angle(complex(a,j)))%360,abs(complex(a,j))); 
            for sg,o in ((1,10),(-1,16)):
                MM[sg]=np.array([[a,-j*sg],[j*sg,a]])
                for k,s in enumerate(Si): P[(s,sg)]=b[o+2*k:o+2+2*k]
    # place of the axis (room) where the twist would be zero, by side and kind; solve in the hand frame of a typical turn: use every W of that side and average
    for s,k in kinds:
        g=[GG[n] for n in i if R[n]["side"]==s and R[n]["q"]==k]
        if not g: continue
        v=[]
        for x in g:
            z=x[:,2*Si.index(s):2*Si.index(s)+2]; v.append(z.T@(-np.linalg.inv(MM[k])@(z@P[(s,k)])))
        out[(s,k)]=np.mean(v,0)
    return out
f=free(np.arange(len(R))); rng=np.random.default_rng(3); by=[np.flatnonzero(tour==t) for t in TT]; B=[]
for _ in range(400):
    try: B.append(free(np.concatenate([by[j] for j in rng.integers(0,len(by),len(by))])))
    except Exception: pass
for k,v in f.items():
    s=np.std([b[k] for b in B if k in b],0); print(k,np.round(v,2),"+-",np.round(s,2), "" if k not in("half","quarter") else f"swing by angle {2*(270-v[0]):.0f}, share {v[1]/(2*np.sin(np.radians(270-v[0]))):.2f}")
# common axis per side, own share and swing for half and for quarter turns (10 numbers)
def p10(p,i): 
    r_=[]
    for n in i:
        r=R[n]; h=abs(r["q"])==2; S=Rz(-np.sign(r["q"])*np.radians(100*(p[1] if h else p[3])))-np.eye(2); r_.append((p[0] if h else p[2])*S@(C[n]-GG[n]@p[4:]))
    return np.array(r_)
def fit10(i): return least_squares(lambda p:(p10(p,i)-Y[i]).ravel(),[.68,1.5,.68,.75,.3,-.3,.1,-.5,-.2,.3]).x
P=np.zeros_like(Y)
for t in TT: P[tour==t]=p10(fit10(np.flatnonzero(tour!=t)),np.flatnonzero(tour==t))
e=lambda m:round(1-((Y[m]-P[m])**2).sum()/(Y[m]**2).sum(),3); print("10 numbers, one axis per side, own share and swing:",e(half),e(~half),e(half|~half),fit10(np.arange(len(R))).round(2))
old=np.isin(se,["D10","PR2"]); P[~old]=p10(fit10(np.flatnonzero(old)),np.flatnonzero(~old)); print(" from D10+PR2 on later:",e(half&~old),e(~half&~old),e(~old))
print("B axis, fitted (9 numbers) against measured before and after, distance in deg:")
fx={"+x":(.31,-.32),"+y":(.13,-.54),"-y":(-.22,.27)}
for s in Si:
    a=np.mean([(r["W"]@r["b0"])[list(AX[s])] for r in R if r["side"]==s],0); b=np.mean([(r["W"]@r["b1"])[list(AX[s])] for r in R if r["side"]==s],0); print(s,"before",a.round(2),np.linalg.norm(a-fx[s]).round(2),"after",b.round(2),np.linalg.norm(b-fx[s]).round(2),"length fitted",np.linalg.norm(fx[s]).round(2))
# measured axis used as it is, only share and swing fitted
for nm,key in (("before","b0"),("after","b1")):
    best=max(((lambda D:(1-((Y-D*((D*Y).sum()/(D*D).sum()))**2).sum()/(Y**2).sum(),(D*Y).sum()/(D*D).sum(),ab))(np.array([(Rz(-np.sign(r["q"])*np.radians(ab[0] if abs(r["q"])==2 else ab[1]))-np.eye(2))@(C[n]-r[key][:2]) for n,r in enumerate(R)])) for ab in GRID)); print("axis as measured",nm,"nothing fitted but share and swings: explained",np.round(best[0],2),"share",np.round(best[1],2),best[2])
