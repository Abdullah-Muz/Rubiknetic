from lib import *
START=np.array([[0,0,1],[1,0,0],[0,1,0]],float)
def worlds():
    """nominal orientation of arm A's hand in the room at every receive, from the cube's nominal orientation in the room"""
    D={}
    for o in O:
        P={k:v for k,_,v,_ in o["pe"]}; U=START.copy(); k=0; ca=[s for s in o["steps"] if s["kind"]=="reorient"]
        for op in o["ops"]:
            if op["op"]=="carry": U=np.round(np.array(ca.pop(0)["R_after"],float))
            if op["op"] in("a_receive","b_receive"):
                k+=1; n=f"H3_{k}" if op["op"]=="b_receive" else f"R6_{k}"
                if n in P: D[o["set"],o["tour"],k]=(U@near(P[n]["A"][0]).T, U@near(P[n]["B"][0]).T, sg(op["A"]))
            if op["op"]=="turn": pass
    return D
if __name__=="__main__":
    D=worlds(); c=defaultdict(int)
    for k,(a,b,g) in D.items(): c[g,str(a[:,2]+0),str(a[:,1]+0),"B",str(b[:,2]+0)]+=1
    for k,v in sorted(c.items()): print(k,v)
def at_ops():
    D={}
    for o in O:
        P={k:v for k,_,v,_ in o["pe"]}; U=START.copy(); k=0; ca=[s for s in o["steps"] if s["kind"]=="reorient"]; W=None; n=0; first="H0"
        A0=near(P["H0"]["A"][0]); W=U@A0.T
        for i,op in enumerate(o["ops"]):
            if op["op"] in("a_receive","b_receive"):
                k+=1
                if op["op"]=="a_receive" and f"R6_{k}" in P: W=U@near(P[f"R6_{k}"]["A"][0]).T
            if op["op"]=="turn": D[o["set"],o["tour"],i]=(W,W)
            if op["op"]=="carry":
                U2=np.round(np.array(ca.pop(0)["R_after"],float)); W2=U2@U.T@W; D[o["set"],o["tour"],i]=(W,W2); U,W=U2,W2
    return D
