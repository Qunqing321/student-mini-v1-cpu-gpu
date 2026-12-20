#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep -E 'student-mini-gpu-final-525254|run_top.sh|run_student_mini_platform_physical' | grep -v grep
