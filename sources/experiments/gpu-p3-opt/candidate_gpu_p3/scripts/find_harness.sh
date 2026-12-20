#!/usr/bin/env bash
echo "== test_litex / runner / tb"
find /mnt/d /mnt/e /home/qunqing -name 'test_p1_litex_b0.py' -o -name 'test_p3_litex_b0.py' -o -name 'runner.py' -o -name 'student_mini_p3_gate_activity_tb.sv' -o -name 'test_p3_b12_output_row_base_litex.py' 2>/dev/null | head -50
echo "== deepseek any"
find /mnt/d /mnt/e /home/qunqing -iname '*deepseek*' 2>/dev/null | head -50
echo "== physical packages"
find /mnt/d /mnt/e -path '*physical-packages*' -maxdepth 12 2>/dev/null | head -30
