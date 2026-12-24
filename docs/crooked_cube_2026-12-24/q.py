from lib import *
import press_forces as PF
W=np.array([r["c"] for r in events() if r["op"]=="turn" and r["hold"]=="c1" and r["side"]!="+x"])
for a,b in((3.4,17.4),(-2,12),(-7,7)):
    PF.NEAR,PF.FAR=a,b
    for aft in(.7,1.,1.5): x=PF.summary(PF.press("y",4.,W,("palm",),after=aft),"y"); y=PF.summary(PF.press("y",4.,W,("palm","out"),after=aft),"y"); print("tip from",a,"to",b,"mm; after contact",aft,"one push",x["before"],"->",x["after"],"shift",x["shift_mm"],"| both ways",y["after"],y["shift_mm"])
