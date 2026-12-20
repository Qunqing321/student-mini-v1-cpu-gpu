#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep -E 'top-33da-route|student-mini-gpu-final-33da.*5_2_route|detail_route.tcl' | grep -v grep
