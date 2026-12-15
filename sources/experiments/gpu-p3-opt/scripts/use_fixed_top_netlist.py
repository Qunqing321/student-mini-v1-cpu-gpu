from pathlib import Path
for p in ['/mnt/d/student-mini-v1-gpu-resign/scripts/build_gate_netlist_verilator_cmd.py',
          '/mnt/d/student-mini-v1-gpu-resign/scripts/build_gate_netlist_build_cmd.py']:
    f = Path(p)
    s = f.read_text()
    old = "str(BASE / 'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/1_2_yosys.v')"
    new = "str(BASE / 'work/gate-netlist/1_2_yosys.fixed.v')"
    if old in s:
        s = s.replace(old, new)
        f.write_text(s)
        print('updated', p)
    else:
        print('pattern not found in', p)
