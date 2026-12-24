from lib import *
from world import worlds
WD=worlds()
def allpairs(hold):
    out=[]
    for o in O:
        if o["hold"]!=hold: continue
        P={k:v for k,_,v,_ in o["pe"]}; k=0; ops=o["ops"]
        for i,op in enumerate(ops[:-1]):
            if op["op"] in("a_receive","b_receive"): k+=1
            if op["op"]=="b_receive" and ops[i+1]["op"]=="a_receive" and f"R4_{k+1}" in P:
                A=lambda n:P[n]["A"][0]; B=lambda n:P[n]["B"][0]; h=f"_{k}"; r=f"_{k+1}"
                Qb=near(B("H3"+h)@A("H3"+h).T); Qa=near(A("R3"+r)@B("R3"+r).T); T=Qa@Qb
                p=dict(set=o["set"],tour=o["tour"],k=k+1,frm=sg(op["A"]),to=sg(ops[i+1]["A"]),W=WD[o["set"],o["tour"],k+1][0],Wh=WD[o["set"],o["tour"],k][0],WB=WD[o["set"],o["tour"],k][1],s=T@cr(A("Z"+h)),e=cr(A("R6"+r)))
                sl=lambda X,a,b:cr(X(b))-cr(X(a))
                p["A holds, B closes: cube turns in A"]=T@sl(A,"H1"+h,"H3"+h)
                p["A lets go: cube turns in B"]=Qa@sl(B,"H3"+h,"H4"+h)
                p["B holds alone"]=Qa@sl(B,"H4"+h,"R1"+r)
                p["A closes: cube turns in B"]=Qa@sl(B,"R1"+r,"R3"+r)
                p["B lets go: cube turns in A"]=sl(A,"R3"+r,"R6"+r)
                p["hands moved against each other between the two double grips"]=Qa@cr(B("H3"+h)@A("H3"+h).T)+cr(A("R3"+r)@B("R3"+r).T)
                p["approach of B"]=T@sl(A,"Z"+h,"H1"+h)
                out.append(p)
    return out
if __name__=="__main__":
  for hold in("c1","straddle"):
    P=allpairs(hold); names=[n for n in P[0] if " " in n]
    print("==",hold,len(P)); g=defaultdict(list)
    for p in P: g[p["frm"],p["to"]].append(p)
    for k,v in sorted(g.items()):
        print(k,len(v),"NEW PART in the room (x,y,z): mean",np.mean([p["W"]@(p["e"]-p["s"]) for p in v],0),"sd",np.std([p["W"]@(p["e"]-p["s"]) for p in v],0))
        for n in names: X=np.array([p["W"]@p[n] for p in v]); print("     %-62s"%n,X.mean(0),"sd",X.std(0))
        X=np.array([p["e"]-p["s"]-sum(p[n] for n in names) for p in v]); print("      left over",np.abs(X).max().round(3))
