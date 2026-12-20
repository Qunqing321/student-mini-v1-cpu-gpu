#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep -E 'q0-timing|detail_route_antenna_fresh|run_block_recovery.py' | grep -v grep
echo "---"
free -m | head -2
