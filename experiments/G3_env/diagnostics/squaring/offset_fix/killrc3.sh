pkill -f '[x]args -P 7 -I{} bash -c run' ; pkill -f '[o]f_run.py.*t0_rc3_'; sleep 2
echo "left: $(pgrep -fc '[o]f_run.py')"; ls /mnt/c/dev/Rubiknetic/experiments/G3_env/diagnostics/squaring/offset_fix/runs | grep -c 'rc3.*json$'
