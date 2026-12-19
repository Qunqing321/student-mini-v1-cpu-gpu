#!/usr/bin/env bash
set -u
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
F=$(grep -rl 'module VX_mem_bank_adapter' "$W" 2>/dev/null | head -1)
echo "FILE=$F"
sed -n '1,160p' "$F"
