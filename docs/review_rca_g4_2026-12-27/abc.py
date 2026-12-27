import sys; sys.modules["mujoco"]=None
exec(open("chain.py").read().split('print("one step, quarter turns')[0])
import math
Jall={n:(fit9(A) if n=="swing9" else ls(XX[n],Y)) for n in names}; FR="free answer 2x2 + push side,direction"
print("half turns in the ten tours:",sum(r["set"]=="AIM3" and r["cell"]!="without" and r["q"]==2 for r in R),"aimed",len(F),"| PR3+PR2+D10 one-layer half turns",sum(r["set"] in("PR3","PR2","D10") and r["q"]==2 for r in R))
def flown(rq,rg,judge,MM=None,fol=.93,near=False):
    o=[]
    for f in F:
        T_=f"d{f['tour']}"; wi=ix[(T_,f["tag"],"aimed")]; c,W,s,_=chain(plans[T_],rq)[f["tag"]]
        a=lim(goal(rg,W,s)-c[:2]); d=fol*(a+np.array(f["hand_deg"][:2])); c1=wi["c"][:2]
        w=wi["w"].copy(); w[:2]+=tw(judge,W,2,s,c1+d,Jall)-tw(judge,W,2,s,c1,Jall); o.append(np.linalg.norm(w))
    return np.array(o)
tt=np.array([f["tour"] for f in F]); wi_=np.array([ix[(f"d{f['tour']}",f["tag"],"aimed")]["rot"] for f in F]); wo_=np.array([ix[(f"d{f['tour']}",f["tag"],"without")]["rot"] for f in F])
V={"A today's table (flown)":flown("table","table","swing9")}
assert np.abs(V["A today's table (flown)"]-wi_).max()<1e-3
for rq in ("swing7","swing9",FR,"push20 (side and direction)"): V["new: "+rq[:12]+", goal of the table"]=flown(rq,"table","swing9")
V["new: swing9, own goal"]=flown("swing9","swing9","swing9"); V["new: free, own goal"]=flown(FR,FR,FR)
old37=np.array([r["rot"] for r in R if r["q"]==2 and r["cell"]=="record" and r["set"] in("D10","PR2","PR3")])
def fit(x):
    ks=np.linspace(.8,5,85); s=np.array([np.mean(x**k)**(1/k) for k in ks]); ll=[np.sum(np.log(k/a)+(k-1)*np.log(x/a)-(x/a)**k) for k,a in zip(ks,s)]; i=int(np.argmax(ll)); return ks[i],s[i]
def p(x): k,s=fit(x); return math.exp(-(2/s)**k)
LEFT=1-.95**(1/20); Q=.03
def three(p1,al=LEFT):
    rn=(1-p1)**16*(1-Q)**.5*(1-al)**10; sc=(1-p1)**38.4; full=(1-p1)**38.4*(1-Q)**1.2*(1-al)**24; return rn,sc,rn*sc,rn*full
u=np.unique(tt); g=np.random.default_rng(11); J=[np.concatenate([np.flatnonzero(tt==x) for x in g.choice(u,10)]) for _ in range(1500)]
base=None; keep={}
for n,x in V.items():
    pt=three(p(x)); B=np.array([three(p(x[j])) for j in J]); keep[n]=B; ms=(x**2).mean(); nt=(tt!=887114)
    print(f"{n:42s} ms {ms:.2f} without 887114 {(x[nt]**2).mean():.2f} max {np.sort(x)[-3:].round(2)} better {int((x<wi_-1e-6).sum())} worse {int((x>wi_+1e-6).sum())} p {p(x):.4f}")
    for k,l in enumerate(("round passes","scored run no turn above 2.0","both","both and all else")): print("     ",l,round(pt[k],2),"median",np.median(B[:,k]).round(2),"10-90 %",np.quantile(B[:,k],[.1,.9]).round(2),"2.5-97.5",np.quantile(B[:,k],[.025,.975]).round(2))
    if base is None: base=B
    else: print("      minus A, both:",np.quantile(B[:,2]-base[:,2],[.1,.5,.9]).round(2),"better in",np.mean(B[:,2]>base[:,2]).round(2))
# the same without the tour that made the idea
nt=tt!=887114
for n,x in V.items(): print("without tour 887114:",n,"p",round(p(x[nt]),5),"round, scored, both",np.round(three(p(x[nt]))[:3],2))
# power of a new test: paired change per tour, resampled tours
x=V["new: swing9, goal of the table"]
for n in list(V)[1:]:
    x=V[n]; d=np.array([(x[tt==a]**2-wi_[tt==a]**2).sum() for a in u]); m=d.sum()/len(F); sd=d.std(ddof=1)/2.7; print(n,"change per turn",m.round(3),"spread of a tour's mean",sd.round(2),"tours for 80 % power",round((2.8*sd/m)**2))
# author's odds against count
for q_,nme in ((.0074,"author aimed"),(p(wi_),"Weibull aimed"),(.0231,"author without"),(p(np.r_[old37,wo_]),"Weibull without (64)"),(1/27,"count aimed"),(1/64,"count without")): print(nme,round(q_,4),"16 turns",round(1-(1-q_)**16,2),"38.4 turns",round(1-(1-q_)**38.4,2),"chance to see at least one in 27",round(1-(1-q_)**27,2))
from scipy.stats import beta
print("1 of 27 exact 95 %",beta.ppf(.025,1,27).round(4),beta.ppf(.975,2,26).round(3))
B=np.array([p(wi_[j]) for j in J]); print("Weibull aimed, odds of at least one, 95 %: 16 turns",np.quantile(1-(1-B)**16,[.025,.1,.5,.9,.975]).round(2),"38.4",np.quantile(1-(1-B)**38.4,[.025,.1,.5,.9,.975]).round(2))
# hours until a passed round
for n in ("A today's table (flown)","new: swing9, goal of the table"):
    r_=keep[n][:,0]; print(n,"expected hours to a passed round, 27 each, 47 per new try:",np.quantile(27.4+(1-r_)/r_*47.4,[.1,.5,.9]).round(0),"+20 first",np.quantile(47.4+(1-r_)/r_*47.4,[.1,.5,.9]).round(0))
