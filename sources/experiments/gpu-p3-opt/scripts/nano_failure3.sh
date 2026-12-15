#!/usr/bin/env bash
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/nano-gpu-sessions/97736fbaa3cca9db4638bef72dab02a4b5ca942dd2aaecc2a649add517b657a3
echo "== q00 execute child log"
cat "$B/q00-gpu-execute.log"
echo "== prepare runs"
P=$(ls -dt /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/native-gpu/*/ | head -1)
echo "P=$P"
R=$(ls -dt "$P"/simx-*/ | head -1)
echo "R=$R"
for f in configure kernel compile execute; do echo "-- $f"; tail -30 "$R/$f.log" 2>/dev/null; done
echo "== build sw"
ls "$P/vortex-build/sw" 2>/dev/null
echo "== completion"
python3 - <<PY
import json
p="$R/completion.json"
try:
    d=json.load(open(p))
    print(d.get('reason'))
    print(d.get('stages'))
except Exception as e: print(e)
PY
