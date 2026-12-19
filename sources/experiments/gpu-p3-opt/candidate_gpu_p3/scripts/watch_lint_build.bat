@echo off
wsl.exe -e bash -lc "while ! grep -q '^rc=' /mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/lint.log; do sleep 30; done; if grep -q '^rc=0' /mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/lint.log; then bash /mnt/d/student-mini-v1-gpu-resign/scripts/run_gate_netlist_build.sh; fi"
