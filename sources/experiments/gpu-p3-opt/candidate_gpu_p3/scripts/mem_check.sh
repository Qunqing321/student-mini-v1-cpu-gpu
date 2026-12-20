#!/usr/bin/env bash
ps -eo pid,rss,comm,args --sort=-rss | head -12
echo ---
ps -eo pid,rss,comm,args | grep -E 'verilator|sv2v|gen_sources' | grep -v grep | head -8
echo ---
free -m | head -2
