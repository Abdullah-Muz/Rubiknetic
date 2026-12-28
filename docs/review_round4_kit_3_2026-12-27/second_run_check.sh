cd "${1:?folder of a clone}"; K=experiments/E9_scored_g4/pilot_r4; X=/tmp/r28x_pr4; rm -rf $X; mkdir -p $X
cp $K/common.sh $X/new.sh; git -c safe.directory='*' show a6b00eb0:$K/common.sh > $X/old.sh 2>/dev/null
echo "own group number and process: $(ps -o pgid= -p $$ | tr -d ' ') $$"
cd $X
for v in old new; do for n in compile_plans measure_gaps run_pilot after_round run_proof_a; do printf '. ./%s.sh\nREPO=$PWD\nalone\necho free\n' $v > $n.sh; f=0; for i in $(seq 25); do bash $n.sh > out 2> err && f=$((f+1)); done; echo "$v $n.sh: free $f of 25 | $(tail -1 err | sed 's/^ *//' | cut -c1-90)"; done; done
# called with the long relative path, and through a second shell, as the window does
mkdir -p experiments/E9_scored_g4/pilot_r4; cp new.sh run_pilot.sh experiments/E9_scored_g4/pilot_r4/; f=0; for i in $(seq 25); do bash -c 'bash experiments/E9_scored_g4/pilot_r4/run_pilot.sh; true' > out 2> err && grep -q free out && f=$((f+1)); done; echo "long path through a second shell: free $f of 25"
# a real second run must be seen
cat > sleeper.sh <<'S'
sleep 20
true
S
for w in "bash run_pilot_x/run_pilot.sh" "bash run_pilot_x/compile_plans.sh" "/home/fwdev/.venvs/rubiknetic/bin/python -B run_pilot_x/gap_check.py" "/home/fwdev/.venvs/rubiknetic/bin/python -u run_pilot_x/E9_scored_g4/run.py" "/home/fwdev/.venvs/rubiknetic/bin/python -B run_pilot_x/proof_run_a.py" "/home/fwdev/.venvs/rubiknetic/bin/python -B run_pilot_x/plan_table.py" "bash run_pilot_x/measure_gaps.sh" "bash run_pilot_x/run_proof_a.sh"; do
 mkdir -p run_pilot_x/E9_scored_g4; t=${w##* }; case $t in *.sh) cp sleeper.sh $t;; *) echo 'import time; time.sleep(20)' > $t;; esac
 $w & q=$!; sleep .4; s=0; for v in old new; do sed "s/new.sh/$v.sh/" run_pilot.sh > run_pilot2.sh; printf '. ./%s.sh\nREPO=$PWD\nalone\necho free\n' $v > t_$v.sh; for i in 1 2 3 4 5; do bash t_$v.sh > out 2> err; grep -q " $t" err && s=$((s+1)); done; echo -n "$v sees it $s of 5; "; s=0; done; echo " <- $w"; pkill -P $q 2>/dev/null; kill $q; wait $q 2>/dev/null
done
rm -rf $X
