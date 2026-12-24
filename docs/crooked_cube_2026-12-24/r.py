from h import *
PP={(p["tour"],p["k"]):p for p in allpairs("c1")}
for t,tag in(("s28156","t2"),("s28156","t4"),("s28160","t8"),("s28154","t4"),("s28154","t6")):
    r=next(x for x in E if x["op"]=="turn" and x["tour"]==t and x["tag"]==tag); p=PP[t,r["k"]]; W=r["WT"]
    W0=p["W"]; c=W@r["c"]; size=np.linalg.norm
    car=[x for x in E if x["op"]=="carry" and x["tour"]==t and x["k"]==r["k"] and x["i"]<r["i"]]
    print(t,tag,r["side"],r["move"],"before the turn, A axes",r["c"],"| came with the cube",(p["s"]),"| added by the two handoffs",(p["e"]-p["s"]),"of it hands",p[HN],"| carry",(car[0]["c1"]-car[0]["c0"]) if car else "-")
