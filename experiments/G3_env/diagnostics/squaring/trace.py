import sys, json, numpy as np
for tag in sys.argv[1:]:
    T=np.load(f"runs/{tag}_start.npy"); m=json.load(open(f"runs/{tag}.json"))
    print("==",tag,"events",m["events"]," start",{k:round(v,3) for k,v in m["start"].items() if isinstance(v,float)})
    print("  t     rot_core x    y     z  |  padE  padD  stand | ctrlA drvA | core-nominal x y z mm")
    for r in T[::max(1,len(T)//40)]:
        print("  %.3f %6.2f %6.2f %6.2f | %5.1f %5.1f %5.2f | %.3f %.3f"%tuple(r[:9]) + ("" if len(r)<12 else " | %5.2f %5.2f %5.2f"%tuple(r[9:12])))
