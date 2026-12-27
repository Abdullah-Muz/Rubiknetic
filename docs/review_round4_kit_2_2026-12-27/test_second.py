"""second reader, second look: breaks, giving up, and what the word is then"""
import copy,json,os,signal,subprocess,sys,time
from pathlib import Path
import pytest
import test_kit as K_
from test_kit import RD,PA,RL,S,K,REPO,STEP3,aim,causes,clone,env,fresh,git,go,way
def end(d,name):
    code,text=go(d,"after_round.sh",name); f=d/f"experiments/D36_pilot_report/results/{name}_reading.json"
    r=json.loads(f.read_text()) if f.is_file() else {}; print("  ->",name,"exit",code,"|",r.get("mechanical_outcome"),"| failing",r.get("failing_trials"),"| also",str(r.get("also"))[:200],"|",r.get("undecidable_why")); return code,text
def pilot(d,n=1,**k):
    for _ in range(n): c,t=go(d,**k)
    print("  pilot exit",c,[x for x in t.splitlines() if x.startswith(("start ","INCOMPLETE","REFUSED"))][-7:]); return c,t
@way
def test_two_failed_then_crash_then_nobody_comes(clone):
    d=clone; print("\nB1 failed tour, crash, nobody starts again, nobody says --end"); fresh(d,{"2:28174":"core_rot","2:28175":"vanished"}); pilot(d); c,t=go(d,"after_round.sh","b1"); print("  after_round without --end:",c,t.strip()[-120:]); go(d,"run_pilot.sh","--end","x"); end(d,"b1")
@way
def test_two_failed_in_the_last_start(clone):
    d=clone; print("\nB2 failed tour in the last of six starts"); fresh(d,{**{f"{k}:28174":"killed" for k in (2,3,4,5)},"6:28174":"core_rot","6:28175":"killed"}); pilot(d,6); print("  causes",causes(d)); end(d,"b2")
@way
def test_two_first_record_failed_and_given_up_at_the_planned_stop(clone):
    d=clone; print("\nB3 first tour failed, given up right after the planned stop (record without a ledger line)"); fresh(d,{"1:28173":"core_rot"}); L=d/K/"logs"; L.mkdir(parents=True); e=env(d); a=[str(L),str(d/K/"run/results"),str(d/K/"trials.json")]
    subprocess.run([e["PR4_P"],"-B",f"{K}/starts.py","begin",*a],cwd=d,env=e,capture_output=True)
    c=subprocess.run([e["PR4_P"],"-u","experiments/E9_scored_g4/run.py","smoke","--trials",f"{K}/trials.json","--smoke-dir",f"{K}/run","--stop-after","1","--stop-point","after_link"],cwd=d,env=e,capture_output=True,text=True); (L/"start1.log").write_text(c.stdout+c.stderr+f"start1 exit {c.returncode}\n"); print("  runner",c.returncode,c.stdout[-200:])
    c,t=go(d,"run_pilot.sh","--end","enough"); print("  --end",c); end(d,"b3")
@way
def test_two_refused_start_shifts_the_numbers(clone):
    d=clone; print("\nE3 a start refused by the runner between two others"); fresh(d,{"2:28175":"killed"}); pilot(d); x=d/K/"run/results/PR4/strange.json"; x.write_text("{}"); pilot(d); x.unlink(); pilot(d); print("  causes",causes(d)); end(d,"e3")
@way
def test_two_kinds_of_kill(clone):
    d=clone
    for n,s in (("h1 ours x4",{f"{k}:28174":"killed" for k in (2,3,4,5)}),("h2 foreign, then none",{"2:28174":"foreign","3:28174":"vanished"}),("h3 foreign once",{"2:28174":"foreign"}),("h4 none once",{"2:28174":"vanished"}),("h5 none in two tours",{"2:28174":"vanished","3:28175":"vanished"})):
        fresh(d,s); print("\nH",n)
        for _ in range(6):
            c,t=go(d)
            if c in (0,4): break
        print("  exit",c,causes(d))
@way
def test_two_power_cut(clone):
    d=clone; print("\nH6 power cut in the middle of a tour (whole group killed), other boot number"); fresh(d,{f"2:28174":"killed"})
    p=subprocess.Popen(["bash",f"{K}/run_pilot.sh"],cwd=d,env=env(d),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,start_new_session=True); f=d/K/"logs/pids2.txt"
    for _ in range(600):
        if f.is_file() and (d/K/"logs/start2.log").is_file() and "start 2:" in (d/K/"logs/start2.log").read_text(): break
        time.sleep(.05)
    time.sleep(.3); os.killpg(p.pid,signal.SIGKILL); p.wait(); (d.parent/"script").write_text("{}"); time.sleep(1); c,t=pilot(d,PR4_BOOT="b2"); print("  causes",causes(d)); end(d,"h6")
def rep(state,bad=None,d8="PASS"):
    return {"status":{"run_state":{"state":state}},"a_verdict_criteria":{"per_trial":[{"id":f"PR4/s{s}","pass_":s!=bad} for s in RL.SEEDS[:4]],"verdict":{"status":"NOT_COMPLETE"},"d8_judged_summary":{"gate":d8}},"h_round2":{"counting":{"all":{"n_tours":4,"n_pass":4,"n_fail":0,"n_not_evaluated":0}},"kill_resume_check":{"overall":"PASS"}},"e_carry_slip":{"summary":{"n_rca_required":0}},"c_resources":{"peak_rss_mb_max":1}}
def test_two_words():
    ts={"trials":[{"exp":"PR4","tid":f"s{s}","hold":"c1"} for s in RL.SEEDS]}; J=lambda x,st:{"status":st,"per_tour":{"s28175":{"verify_g4":x}}}
    print(); f=lambda *a:{k:RD.reading(a[0],ts,a[1])[k] for k in ("mechanical_outcome","failing_trials","undecidable_why")}
    print("R1 incomplete, second judge alone fails a finished tour:",f(rep("INCOMPLETE"),J(False,"DISAGREE"))); print("R2 incomplete, first judge alone fails it:",f(rep("INCOMPLETE",28175),J(True,"DISAGREE"))); print("R3 incomplete, pose check FAIL:",f(rep("INCOMPLETE",d8="FAIL"),J(True,"AGREE")))
def test_two_proof_a():
    rec=json.loads((STEP3/"SEALED_tour.json").read_bytes()); first=rec["A7d_log"][0]["k"]
    for x in rec["A7d_log"]+[y for h in rec["handoff_logs"].values() for y in h.get("A7d",[])]:
        w=x["windows"]; q=next(v for v in w if v["decision"]!="recheck"); x["present_rule"]={"result":q["decision"],"t":q["t1"]}
        if x["k"]==first: x.update(fingers_waited=1,present_rule={"result":"drop","t":w[0]["t1"]},windows=[{**w[0],"decision":"recheck"},{**w[0],"t0":w[0]["t1"],"t1":w[0]["t1"]+.15}],t_decision=w[0]["t1"]+.15)
    rec["online_rules"].update(A7d_fingers=True,aim=RL.aims.REGISTERED); rec["aim"]=json.loads(json.dumps(aim.angles(RL.read(PA.PLAN)["ops"])[1])); rec["experiment"]="PROOF_A"
    def rel(r,k): return [a for a in r["A7d_log"]+[y for h in r["handoff_logs"].values() for y in h.get("A7d",[])] if a["k"]==k]
    A={"nothing":lambda r:0,"t16 3.9 deg instead of 2.12":lambda r:r["turn_logs"]["t16"]["move"].update(core_rot_deg=3.9),"release 11: result ok, last look has no load":lambda r:[a["windows"][-1].update(mean_N=0.0) for a in rel(r,11)],"release 13: decision text wrong":lambda r:[a["windows"][-1].update(decision="recheck") for a in rel(r,13)],
       "release 1: second look has no load":lambda r:[a["windows"][1].update(mean_N=0.0) for a in rel(r,1)],"release 1: width not written":lambda r:[a["windows"][1].pop("apB_mm") for a in rel(r,1)],"missed detection at t4 too":lambda r:r["missed_detections"].append({**r["missed_detections"][0],"at":"t4"} if isinstance(r["missed_detections"][0],dict) else "t4"),
       "drift 1.4 at t16":lambda r:r["turn_logs"]["t16"]["move"].update(nontarget_drift_deg=1.4),"handoff pose missing":lambda r:r["phase_end_core_pose"].pop("H6_1"),"new log missing":lambda r:r.pop("turn_places",None),"state wrong":lambda r:r.update(state_matches_expected=False),"end state other":lambda r:r.update(final_observed_state="x")}
    print()
    for n,f in A.items():
        x=copy.deepcopy(rec); f(x); print(f"F {n:46s}",[s[:110] for s in PA.judges_say(x,first)] or "LET PASS")
