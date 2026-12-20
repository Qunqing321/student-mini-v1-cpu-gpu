#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep -E 'run_q2_finish|run_block_recovery.py --run /mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery|antenna_round_near.tcl' | grep -v grep
