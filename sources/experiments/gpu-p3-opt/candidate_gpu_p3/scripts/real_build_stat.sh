#!/usr/bin/env bash
set -u
L=/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build2.log
ls -l --time-style=+%H:%M:%S "$L"
wc -l "$L"
printf 'warnings '; grep -c 'Warning' "$L" || true
printf 'errors '; grep -c 'Error' "$L" || true
ps -o pid,etime,time,pcpu,pmem,rss,args -p 873 2>/dev/null | cut -c1-140
