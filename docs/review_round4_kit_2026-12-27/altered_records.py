import sys; sys.modules["mujoco"]=None
import copy,json
sys.path[:0]=["tests","tools","src","."]
import test_g4_round4 as T
C,V=T.C,T.V
def judge(rec,t):
    a=C.evaluate_record(rec,draw_seed=t["draw_seed"],expected_moves=t["sequence"],aim_angles=T.CHECK.expected_of_file(T.REPO/t["plan"])); b=V.judge_record(rec,t,"smoke",None,V.aim_of_trial(T.REPO,t))
    return a["pass"],b["pass"],(a["failures"] or b["failures"] or ["-"])[0]
tours=[f"s{n}" for n in range(28163,28173)]
print("as new, unaltered:",[judge(*T.as_round_4(x))[:2] for x in tours])
def raw(r,t):   # a round 3 flight filed under PR4 without a word about it
    p=json.load(open(T.E9/f"pilot_r3/run/results/PR3/{t['tid']}.json")); r.clear(); r.update(p)
def rel(r,k=0): return [r["A7d_log"][k]]+[x for h in r["handoff_logs"].values() for x in h.get("A7d",[]) if x.get("k")==r["A7d_log"][k]["k"]]
def many(r,n,last,wait=True,res="ok",mean=0.0):
    for a in rel(r):
        w0=a["windows"][0]; ts=a["t_sep"]; W=[]
        for i in range(n):
            lastone=i==n-1; W.append({**w0,"t0":ts+.15*i,"t1":ts+.15*(i+1),"mean_N":(1.0 if last=="ok" else mean) if lastone else mean,"slope_N_s":0.0,"decision":last if lastone else "recheck","apB_mm":55.2,"apB_in_band":True})
        a["windows"]=W; a["result"]=res; a["mean_N"]=W[-1]["mean_N"]; a["slope_N_s"]=0.0; a["t_decision"]=W[-1]["t1"]; a["fingers_waited"]=n-1 if last=="ok" else n; a["present_rule"]={"result":"drop","t":W[0]["t1"]}
A={
"round 3 flight filed under PR4, says PR3, nothing about the switches":raw,
"same, says D10":lambda r,t:(raw(r,t),r.update(experiment="D10")),
"same, says PR4":lambda r,t:(raw(r,t),r.update(experiment="PR4")),
"experiment missing":lambda r,t:r.pop("experiment"),
"jam_stop text changed":lambda r,t:r["online_rules"].update(jam_stop="off"),
"jam_stop missing":lambda r,t:r["online_rules"].pop("jam_stop"),
"waited 1 look, then ok (should pass)":lambda r,t:many(r,2,"ok"),
"waited 3 looks, ok at 0.60 s (should pass)":lambda r,t:many(r,4,"ok"),
"ok only at 0.75 s, past the horizon":lambda r,t:many(r,5,"ok"),
"never a load, last look recheck, yet ok":lambda r,t:many(r,4,"recheck"),
"never a load, stopped (result drop) but tour goes on":lambda r,t:many(r,4,"recheck",res="drop"),
"waited though fingers closed (width 40)":lambda r,t:(many(r,2,"ok"),[w.update(apB_mm=40.0,apB_in_band=False) for a in rel(r) for w in a["windows"][:1]]),
"waited though fingers closed, in_band lies":lambda r,t:(many(r,2,"ok"),[w.update(apB_mm=40.0) for a in rel(r) for w in a["windows"][:1]]),
"width not written":lambda r,t:[w.pop("apB_mm") for a in rel(r) for w in a["windows"]],
"present_rule missing only in the handoff's copy":lambda r,t:[x.pop("present_rule",None) for h in r["handoff_logs"].values() for x in h.get("A7d",[])],
"release log empty":lambda r,t:r.update(A7d_log=[]),
"one release missing":lambda r,t:r["A7d_log"].pop(),
"horizon 1.2":lambda r,t:r["online_rules"].update(A7d_c2c=[2.5,1.2]),
"twist 2.01, flags say ok":lambda r,t:r["turn_logs"][next(iter(r["turn_logs"]))]["move"].update(core_rot_deg=2.01),
"twist field missing":lambda r,t:r["turn_logs"][next(iter(r["turn_logs"]))]["move"].pop("core_rot_deg"),
"reason of a turn without angle":lambda r,t:r["aim"]["not_aimed"].update({k:"" for k in r["aim"]["not_aimed"]}),
"angle as integer True":lambda r,t:next(iter(r["aim"]["angles_deg"].values())).__setitem__(2,False),
"angle's sign turned":lambda r,t:[v.__setitem__(0,-v[0]) for v in r["aim"]["angles_deg"].values()],
"places of the turns missing (new log)":lambda r,t:r.pop("turn_places",None),
}
for n,f in A.items():
    out=[]
    for x in ("s28163","s28167"):
        rec,t=T.as_round_4(x); rec=copy.deepcopy(rec); tt={**t,"exp":"PR4"}
        try: f(rec,tt); out.append(judge(rec,tt))
        except Exception as e: out.append(("ERR",type(e).__name__,str(e)[:90]))
    print(f"{n:66s}",[o[:2] for o in out],"" if out[0][:2]==(True,True) else str(out[0][2])[:150])
