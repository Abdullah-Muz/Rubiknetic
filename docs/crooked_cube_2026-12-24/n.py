from h import *
import press_forces as PF
b=1.29
H=[r for r in E if r["op"]=="turn" and r["half"] and r["hold"]=="c1" and r["set"]!="D10"]
RE={"+x":(1,2),"+y":(0,1),"-y":(0,1)}
def G(f,X): return 1-sum((f(r)[:2]**2).sum()+r["w"][2]**2 for r in X)/sum((r["w"]**2).sum() for r in X)
def straight(r,part=1.0):
    d=np.zeros(3)
    for a in RE[r["side"]]: d[a]=-part*r["c"][a]
    return r["w"]-b*np.array([d[0],d[1],0])
rng=np.random.default_rng(2); ts=sorted({r["tour"] for r in H}); by={t:[r for r in H if r["tour"]==t] for t in ts}
def ci(f): 
    v=[G(f,[r for i in rng.integers(0,len(ts),len(ts)) for r in by[ts[i]]]) for _ in range(1500)]; return np.percentile(v,[2.5,97.5])
print("half turns PR2+PR3 one layer",len(H)); 
for nm,f in(("perfect on the axes P reaches",lambda r:straight(r)),("all axes",lambda r:r["w"]+b*np.array([*r["c"][:2],0])),("0.7 of the crookedness stays",lambda r:straight(r,.3)),("half stays",lambda r:straight(r,.5))): print(nm,"G %.2f"%G(f,H),ci(f), "chance G >= 0.25 in a drawing", )
four=[("s28156","t4"),("s28160","t8"),("s28154","t4"),("s28154","t6")]; print("the four:",round(G(lambda r:straight(r),[r for r in H if (r["tour"],r["tag"]) in four]),2),"the others:",round(G(lambda r:straight(r),[r for r in H if (r["tour"],r["tag"]) not in four]),2))
for s in("+x","+y","-y"): X=[r for r in E if r["op"]=="turn" and r["half"] and r["hold"]=="c1" and r["side"]==s]; print(s,len(X),"cube AFTER the half turn, room",np.mean([r["WT"]@r["after"] for r in X],0),"sd",np.std([r["WT"]@r["after"] for r in X],0),"before: sd",np.std([r["WT"]@r["c"] for r in X],0))
# force model: softer assumptions
W={"+x":[],"y":[]}
for r in E:
    if r["op"]=="turn" and r["hold"]=="c1": W["+x" if r["side"]=="+x" else "y"].append(r["c"])
W={k:np.array(v)[::3] for k,v in W.items()}
for mu_b in(.8,.4,.1):
    print("friction of B's tips",mu_b,{k:[(n,aft,PF.summary(PF.press(k,n,w,("up","down") if k=="+x" else ("palm",),after=aft,grip_of_b=mu_b),k)["after"]) for n in(4.,) for aft in(.7,1.)] for k,w in W.items()},"before",{k:PF.summary(PF.press(k,4.,w,(),after=.4),k)["after"] for k,w in W.items()})
