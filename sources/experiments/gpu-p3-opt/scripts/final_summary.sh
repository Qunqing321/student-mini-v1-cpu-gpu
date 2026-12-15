#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
for f in \
  "$R/work/runs/q0-final-eco/completion.json" \
  "$R/work/runs/q2-final-eco/completion.json" \
  "$R/work/runs/top-final-eco/completion.json" \
  "$R/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5/completion.json" \
  "$R/work/runs/36cd905a959774577943cfc2d4d3da5766b6619e0dbc5a6a92e8f236d2e46817/completion.json"; do
  echo "== $f"
  python3 - "$f" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(d.get('status'), d.get('variant'))
print('macros', d.get('macro_audit',{}).get('macros'), 'pdn', d.get('macro_audit',{}).get('power_grid'))
PY
done
echo "== fullchip"
grep -a 'worst slack' "$R/work/runs/top-fullchip-sta-signoff.log"
echo "== power"
grep -a 'average_mw\|average_delta_percent\|status' "$R/work/power-30/completion.json" | head -4
