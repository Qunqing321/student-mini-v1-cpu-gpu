#!/usr/bin/env bash
set -u
date '+now %F %T'
ps -eo pid,ppid,etime,pcpu,pmem,comm,args --sort=-pcpu | head -25
echo ===
ps -eo pid,etime,args | grep -iE 'verilator|make|student_mini' | grep -v grep | head -20
echo ===
free -g
