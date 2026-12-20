import re
R='/mnt/d/student-mini-v1-gpu-resign'
for variant in ['student-mini-gpu-block-shift-q0']:
    defpath=f'{R}/work/orfs/results/sky130hd/vortex_physical_top_q0/{variant}/6_final.def'
    want={'wire50309','clkbuf_regs_0_core_clock','delaybuf_0_core_clock','wire49706'}
    with open(defpath, errors='replace') as f:
        for line in f:
            m=re.match(r'\s*-\s+(\S+)\s+sky130_fd_sc_hd__\S+\s*\+', line)
            if m and m.group(1) in want:
                print(line.rstrip())
            if line.startswith('END COMPONENTS'):
                break
