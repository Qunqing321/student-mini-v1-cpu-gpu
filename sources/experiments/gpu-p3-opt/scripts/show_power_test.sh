#!/usr/bin/env bash
for d in /mnt/d/student-mini-v1-gpu-resign/work/power-test/q0/*/ ; do
  echo "== $d"
  grep -a -A6 "Total" "$d/power.rpt" 2>/dev/null | head -14
  python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print('json total_mw', d.get('total_power'))" "$d/power.json" 2>/dev/null
done
