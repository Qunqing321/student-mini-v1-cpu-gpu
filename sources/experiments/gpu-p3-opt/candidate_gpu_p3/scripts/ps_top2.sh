#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep -E 'run_top.sh|run_student_mini_platform_physical|student-mini-gpu-final-1d0e' | grep -v grep
