#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
export PYTHONPATH=/home/qunqing/openram-src-pkg
run() {
  name=$1; ox=$2; oy=$3
  d="$R/work/macros/dogbone/$name"
  mkdir -p "$d"
  cp "$R/work/macros/out/$name/$name.lef" "$R/work/macros/out/$name/$name.gds" "$d/"
  /home/qunqing/venv-openram/bin/python "$R/inputs/sources/scripts/add_openram_via3_dogbones.py" \
    --lef "$d/$name.lef" --gds "$d/$name.gds" --compiler /home/qunqing/OpenRAM/compiler \
    --evidence "$d/dogbone.json" --macro-origin-x "$ox" --macro-origin-y "$oy" > "$d/dogbone.log" 2>&1
  echo "$name exit=$? $(grep -m1 'via3_count' "$d/dogbone.json" | tr -d ' ,')"
}
run vortex_sp_32x256_w1 44.610 1342.200
run vortex_dp_80x64_w4 2234.210 1997.720
run vortex_sp_32x1024_w4 60.250 2878.320
