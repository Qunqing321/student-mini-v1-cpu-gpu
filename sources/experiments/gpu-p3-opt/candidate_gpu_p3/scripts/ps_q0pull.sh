#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep -E 'student-mini-gpu-block-pull-q0|make -C' | grep -v grep
