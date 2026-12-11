#!/bin/sh
# After the c61c batch is complete, collect the night batch c61d (night colour frames kept), 16 val + 200 train seeds.
cd /root/swarm_dev
total=$(grep -c . c61c_seeds.txt)
while :; do
  done_n=$(cat logs/collect_c61c.jsonl 2>/dev/null | wc -l)
  fail_n=$(cat logs/collect_c61c.err 2>/dev/null | wc -l)
  if [ $((done_n + fail_n)) -ge "$total" ] && ! pgrep -f "[c]ollect61.py" >/dev/null; then break; fi
  sleep 30
done
echo "c61d start $(date +%T)" > logs/collect_d.start
export AGENT=v14/drone_agent.py NIGHT_ALT=1
sh collect_queue.sh c61d_val_seeds.txt c61d_val 16 &
sh collect_queue.sh c61d_seeds.txt c61d 28 &
wait
echo "c61d done $(date +%T)" > logs/collect_d.done
