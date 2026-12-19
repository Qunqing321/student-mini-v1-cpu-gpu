#!/usr/bin/env bash
echo "== chain/recovery/eco procs"
ps -eo pid,etime,rss,args | grep -E 'chain_physical|run_block_eco|run_block_recovery|post_route_eco|detail_route' | grep -v grep
echo "== all openroad"
ps -eo pid,etime,rss,args | grep openroad | grep -v grep | cut -c1-160
echo "== chain log"
tail -8 /mnt/d/student-mini-v1-gpu-resign/work/runs/physical-chain.log
echo "== q0 completion"
/usr/bin/python3 - <<'PY'
import json
p='/mnt/d/student-mini-v1-gpu-resign/work/runs/q0-shift/completion.json'
d=json.load(open(p))
print(d.get('status'), d.get('route_drc_errors'), d.get('antenna'), d.get('result_directory'))
PY
