import pickle, itertools, numpy as np
from collections import defaultdict
O=pickle.load(open("rec.pkl","rb"))
Q24=[]
for p in itertools.permutations(range(3)):
    for s in itertools.product((1,-1),repeat=3):
        M=np.zeros((3,3))
        for i,(a,b) in enumerate(zip(p,s)): M[i,a]=b
        if np.linalg.det(M)>0: Q24.append(M)
def rv(R):
    w=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])/2; n=np.linalg.norm(w); return np.degrees(np.arctan2(n,(np.trace(R)-1)/2))*w/max(n,1e-15)
def near(R): Q=max(Q24,key=lambda q:np.trace(R@q.T)); return Q
def cr(R): return rv(R@near(R).T)
def sg(g): return g.split(":",1)[1] if g else None          # "n-x:y+y"
def events():
    """one row per receive and per turn/carry with crookedness before and after"""
    rows=[]
    for o in O:
        P={k:v for k,_,v,_ in o["pe"]}; names=[k for k,*_ in o["pe"]]; k=0; nt=0; car=0; holdA=o["ops"][0]["A"]; seen=set(); last=None
        for i,op in enumerate(o["ops"]):
            base=dict(set=o["set"],tour=o["tour"],hold=o["hold"],i=i,op=op["op"])
            if op["op"]=="a_receive":
                k+=1
                if f"R6_{k}" not in P: break
                q=lambda ph,s: P[f"{ph}_{k}"][s][0]
                rows.append({**base,"k":k,"A":sg(op["A"]),"B":sg(op["B"]),"cB0":cr(q("R1","B")),"cB2":cr(q("R2","B")),"cA2":cr(q("R2","A")),"cA3":cr(q("R3","A")),"cA4":cr(q("R4","A")),"cA6":cr(q("R6","A")),
                  "mis1":cr(q("R1","A")@q("R1","B").T),"mis2":cr(q("R2","A")@q("R2","B").T),"Q":near(q("R2","A")@q("R2","B").T),"Tb":q("T1","B")})
            elif op["op"]=="b_receive":
                k+=1
                if f"H6_{k}" not in P: break
                q=lambda ph,s: P[f"{ph}_{k}"][s][0]
                rows.append({**base,"k":k,"A":sg(op["A"]),"B":sg(op["B"]),"cA0":cr(q("H1","A")),"cA2":cr(q("H2","A")),"cB2":cr(q("H2","B")),"cB3":cr(q("H3","B")),"cB4":cr(q("H4","B")),"cB6":cr(q("H6","B")),
                  "mis1":cr(q("H1","B")@q("H1","A").T),"mis2":cr(q("H2","B")@q("H2","A").T),"Q":near(q("H2","B")@q("H2","A").T)})
            elif op["op"]=="turn":
                t=f"t{k}"
                while t in seen: t+="+"
                seen.add(t)
                if f"TURN_{t}" not in P or t not in o["turns"]: break
                nt+=1; z=P[f"Z_{t}"]["A"][0]; a=P[f"TA_{t}"]["A"][0]; b=P[f"TURN_{t}"]["A"][0]; e=P.get(f"TR_{t}",P[f"TURN_{t}"])["A"][0]
                rows.append({**base,"k":k,"tag":t,"A":sg(op["A"]),"side":op["side"],"move":op["move"],"half":op["move"].endswith("2"),"n":nt,"z":cr(z),"c":cr(a),"after":cr(b),"end":cr(e),"w":rv(b@a.T),"armB":cr(a@P[f"TA_{t}"]["B"][0].T),"R":a,"RB":P[f"TA_{t}"]["B"][0],"rot":o["turns"][t][2]})
            elif op["op"]=="carry":
                car+=1; s="" if car==1 else f"#{car}"
                if f"C2_carry{s}" not in P: break
                a,b=P[f"C1_park{s}"]["A"][0],P[f"C2_carry{s}"]["A"][0]
                if np.linalg.norm(P[f"C2_carry{s}"]["A"][1])>500: break
                rows.append({**base,"k":k,"A":sg(op["A"]),"n":car,"c0":cr(a),"c1":cr(b),"to":sg(o["ops"][i+1]["A"]) if i+1<len(o["ops"]) else None})
    return rows
np.set_printoptions(precision=2,suppress=True)
