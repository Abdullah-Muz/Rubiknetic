"""second reader: starts that never reached the runner"""
import json,shutil,subprocess
from test_kit import *  # noqa
from test_kit import clone,way,go,fresh,causes,K,env
def state(d):
    L=d/K/"logs"; return {"HEAD file":(L/"HEAD_at_launch.txt").exists(),"logs":sorted(p.name for p in L.glob("start*.log")),"causes":causes(d),"runner starts":len((d/K/"run/results/STARTS.txt").read_text().splitlines())}
def finish(d,name):
    for i in range(4):
        code,text=go(d)
        if code==0: break
        print("again after",code,text[-200:])
    print(state(d)); c,t=go(d,"after_round.sh",name); print(name,"after_round exit",c); print("\n".join(t.splitlines()[-12:]))
    r=json.loads((d/f"experiments/D36_pilot_report/results/{name}.json").read_text()); print(json.dumps(r["h_round2"]["kill_resume_check"],indent=0)[:1800]); return c
@way
def test_mine_low_memory_first(clone):
    d=clone; fresh(d,{}); env(d); (d.parent/"low").write_text("MemAvailable: 1000000 kB\n")
    code,text=go(d,PR4_MEMINFO=str(d.parent/"low"),PR4_MEM_WAIT_MAX_S="0"); print(code,text[-400:]); assert code==3
    c=finish(d,"mine_mem"); print("RESULT low memory first:",c)
@way
def test_mine_window_closed_before_runner(clone):
    d=clone; fresh(d,{}); L=d/K/"logs"; L.mkdir(parents=True); e=env(d)
    subprocess.run([e["PR4_P"],"-B",f"{K}/starts.py","begin",str(L),str(d/K/"run/results"),str(d/K/"trials.json")],cwd=d,env=e,capture_output=True)
    c=finish(d,"mine_window"); print("RESULT window closed before the runner:",c)
@way
def test_mine_break_later(clone):
    d=clone; fresh(d,{"2:28175":"killed"}); c=finish(d,"mine_late"); print("RESULT killed in start 2:",c)
@way
def test_mine_every_step_refuses(clone):
    d=clone; fresh(d,{})
    for f,keep in (("proof_a/RESULT.json",None),("gaps.json",None),("beside/angles.json",None),("plan_check.json",None),("trials.json",None)):
        p=d/K/f; old=p.read_bytes(); p.unlink(); git(d,"commit","-q","-am","x"); git(d,"update-ref","refs/remotes/origin/g4-round4-kit","HEAD")
        out=[]
        for s in (("compile_plans.sh",),("run_pilot.sh","--check")):
            c,t=go(d,*s); out.append((s[0],c,(t.strip().splitlines() or [""])[-1][:140]))
        print("without",f,out)
        git(d,"reset","-q","--hard","HEAD~1"); git(d,"update-ref","refs/remotes/origin/g4-round4-kit","HEAD"); assert p.read_bytes()==old
