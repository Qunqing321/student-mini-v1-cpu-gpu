#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep -E 'q0-timing|chain_q0|detail_route_antenna_fresh|fix_q2_nodiodes2' | grep -v grep
