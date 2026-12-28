"""second reader: the round with made-up tours, but the REAL process list, memory, kernel log, clock and computer number; and real signals"""
import json,os,signal,subprocess,time
import test_kit as K_
from test_kit import K,causes,clone,env,fresh,go,way
def real(d):
    w=d.parent/"realps.sh"; w.write_text("#!/bin/bash\nps -eo pid,ppid,args | while IFS= read -r l; do set -- $l; case \"$(readlink /proc/$1/cwd 2>/dev/null)\" in /mnt/c/dev/Rubiknetic_pr4_run*) ;; *) printf '%s\\n' \"$l\";; esac; done\n"); w.chmod(0o755)
    return dict(PR4_PS="ps -eo pid,ppid,args" if not os.environ.get("BUSY") else str(w),PR4_MEMINFO="/proc/meminfo",PR4_KERNEL="",PR4_BOOT="",PR4_WATCH_EVERY_S="5")
def end(d,n):
    c,t=go(d,"after_round.sh",n,**real(d)); print("  after_round",c,[x for x in t.splitlines() if x.startswith(("READING","REFUSED","WARNING"))])
@way
def test_real_pass(clone):
    d=clone; print("\nall real, vanished once"); fresh(d,{"2:28175":"vanished"}); 
    for _ in range(3):
        c,t=go(d,**real(d)); print("  exit",c,[x for x in t.splitlines() if x.startswith(("REFUSED","start 2:","Broken"))][-2:])
        if c in (0,2,4): break
    print("  ",causes(d)); w=json.loads((d/K/"logs/watch2.json").read_text()); print("   watch2: processes",len(w["processes"]),"ours",sum(p["ours"] for p in w["processes"].values()),"kills",len(w["kills"])); end(d,"r1")
def broken(d,sig,name,to_group=True):
    print("\n"+name); fresh(d,{"2:28174":"vanished"}); f=d/K/"logs/start2.log"; o=open(d.parent/"o","w")
    p=subprocess.Popen(["setsid","bash",f"{K}/run_pilot.sh"],cwd=d,env=env(d,**real(d)),stdout=o,stderr=o,stdin=subprocess.DEVNULL,preexec_fn=lambda:[signal.signal(x,signal.SIG_DFL) for x in (signal.SIGINT,signal.SIGHUP)])
    for _ in range(1200):
        if f.is_file() and "start 2:" in f.read_text(): break
        time.sleep(.05)
    time.sleep(.5); os.killpg(os.getpgid(p.pid),sig) if to_group else os.kill(p.pid,sig)
    try: print("  launcher ended with",p.wait(40))
    except subprocess.TimeoutExpired: print("  launcher still there after 40 s")
    time.sleep(2); left=subprocess.run("ps -eo pid,ppid,args | grep -E 'pilot_r4|multiprocessing' | grep -v grep | grep -v pytest | cut -c1-140",shell=True,capture_output=True,text=True).stdout; print("  left behind:",left.strip().splitlines()[:5] or "nothing"); (d.parent/"script").write_text("{}")
    for _ in range(3):
        c,t=go(d,**real(d)); print("  again: exit",c,[x for x in t.splitlines() if x.startswith(("REFUSED",))][-2:])
        if c in (0,4): break
        time.sleep(3)
    print("  ",causes(d))
@way
def test_real_ctrl_c(clone): broken(clone,signal.SIGINT,"Ctrl-C to the whole group"); end(clone,"r2")
@way
def test_real_hup(clone): broken(clone,signal.SIGHUP,"window closed: HUP to the whole group"); end(clone,"r3")
@way
def test_real_kill_launcher(clone): broken(clone,signal.SIGKILL,"only the launcher killed, the runner goes on alone",False); end(clone,"r4")
