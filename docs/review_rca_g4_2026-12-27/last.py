import sys; sys.modules["mujoco"]=None
exec(open("fits.py").read().split("def nested")[0].split('print("leave one tour out')[0])
two=[r for r in pickle.load(open("tab.pkl","rb")) if r["hold"]!="c1"]; y=np.array([r["w"][:2] for r in two]); c=np.array([r["c"][:2] for r in two]); g=np.array([G(r) for r in two])
def pr(n,rs,c,g,tr):
    if n=="swing9": ab,b=fit9(tr); return swing_X(rs,c,g,*ab)@b
    return X_of(n,rs,c,g)@ls(XX[n][tr],Y[tr])
print("two-layer turns",len(two),{n:round(1-((y-pr(n,two,c,g,A))**2).sum()/(y**2).sum(),2) for n in names})
rng=np.random.default_rng(4); o={n:[] for n in ("swing9","push14 (table: half and quarter apart)")}
for _ in range(6):
    C2=C.copy()
    for s in Si:
        for k in (2,1,-1):
            i=[n for n,r in enumerate(R) if r["side"]==s and r["q"]==k]
            for a,b in zip(i,rng.permutation(i)): C2[a]=(R[a]["W"].T@(R[b]["W"]@R[b]["c"]))[:2]
    best=max((lambda X:1-((Y-X@ls(X,Y))**2).sum()/(Y**2).sum())(swing_X(R,C2,GG,*ab)) for ab in GRID); o["swing9"].append(best); X=X_of(N[2],R,C2,GG); o[N[2]].append(1-((Y-X@ls(X,Y))**2).sum()/(Y**2).sum())
print("places swapped",{k:np.round(v,2).tolist() for k,v in o.items()},"true, in sample",round(1-((Y-pr("swing9",R,C,GG,A))**2).sum()/(Y**2).sum(),2),round(1-((Y-pr(N[2],R,C,GG,A))**2).sum()/(Y**2).sum(),2))
# answers to the change alone in P-233's copies (differences from the control)
raw=json.loads(subprocess.run(["git","--no-optional-locks","-c","safe.directory=*","-C","/mnt/c/dev/Rubiknetic","show","25e26a93:experiments/D62_g4_repairs/results/straight_cube_reading_2026-12-24.json"],capture_output=True,check=True).stdout)["turns"]
ST={"half":.5,"c5_sq":0,"minus_half":-.5,"mirror":-1}
for n in (N[2],"swing7","swing9",N[4]):
    s=[0,0]; l=[]
    for k,v in raw.items():
        t,tg=k.split("_"); i=next(i for i,r in enumerate(R) if r["tour"]==t and r["tag"]==tg and r["cell"]=="record"); tr=tour!=t; f=lambda a: pr(n,[R[i]]*4,np.array(a),np.repeat(GG[i:i+1],4,0),tr)
        d=np.array([v["twist"][x][:2] for x in ST])-v["twist"]["control"][:2]; p=f([x*C[i] for x in ST.values()])-f([C[i]]*4); e=((d-p)**2).sum(); s[0]+=e; s[1]+=(d**2).sum(); l.append((R[i]["face"],round(1-e/(d**2).sum(),2)))
    print("change alone",n[:22],round(1-s[0]/s[1],2),l)
D=Path("/mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs"); r=json.load(open(D/"out/aim3/d887114/SEALED_tour.json")); p=json.load(open(D/"aim3_plans/seq_887114.json")); print({k:v["face"] for k,v in r["turn_logs"].items()},[o["move"] for o in p["ops"] if o["op"]=="turn"],r["wall_s"]/3600)
