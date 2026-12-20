#!/usr/bin/env bash
ps -eo pid,ppid,etime,rss,args | grep chain_q0_pull3 | grep -v grep
