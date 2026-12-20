#!/usr/bin/env bash
S=/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-src
echo "pattern=$S/hw*"
find "$S" -type d -path "$S/hw*" | wc -l
find "$S" -type d -path "$S/hw/*" | wc -l
find --version | head -1
