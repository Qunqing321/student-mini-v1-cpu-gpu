#!/usr/bin/env bash
ls /home/qunqing/hosttools/root/usr/bin 2>/dev/null | grep -E '^(make|gcc|g\+\+|cmake|ninja|bison|flex|ld)$'
echo ---
ls /home/qunqing/oss-cad-suite/bin 2>/dev/null | grep -E '^(make|yosys|sv2v|verilator)$'
echo ---
ls /home/qunqing/hosttools/bin | head
