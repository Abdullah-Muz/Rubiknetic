pkill -f '[x]args -P 7 -I{} bash -c run'; pkill -f 'bash queue.sh 7 jobs_full'; pkill -f '[o]f_run.py.*--tag full_rc3_'; sleep 2
echo "left: $(pgrep -fc '[o]f_run.py')"
