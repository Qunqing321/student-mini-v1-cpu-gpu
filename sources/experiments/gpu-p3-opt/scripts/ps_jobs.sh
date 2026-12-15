#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep -E 'chain_q0_direct|student-mini-gpu-block-pull-q0|q2_diode_only' | grep -v grep
