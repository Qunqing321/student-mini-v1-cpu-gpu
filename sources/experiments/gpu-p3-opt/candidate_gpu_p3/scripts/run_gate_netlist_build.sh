#!/usr/bin/env bash
set -u
cd /mnt/d/student-mini-v1-gpu-resign
eval "cmd=($(cat work/gate-netlist/build_cmd.txt))"
"${cmd[@]}" > work/gate-netlist/build.log 2>&1
echo rc=$? >> work/gate-netlist/build.log
