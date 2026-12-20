#!/usr/bin/env python3
import subprocess, sys, json, shutil
from pathlib import Path
REPO=Path('/mnt/d/student-mini-v1-cpu-gpu')
SOURCES=REPO/'sources'
sys.path.insert(0,str(SOURCES))
sys.path.insert(0,str(SOURCES/'shared/python'))
import scripts.student_mini_gate_power as gp
FLOW=Path('/home/qunqing/OpenROAD-flow-scripts/flow')
B=Path('/mnt/e/v2_closure/bank_sweep')
BANK=f'student_mini_cpu_rom_bank_{int(sys.argv[1]):02d}'
IDX=int(sys.argv[1])
ROM=Path('/mnt/e/sram_uarthack/rtl_v2/sim_rom.init')
WORDS=[int(x,16) for x in ROM.read_text().split()]
gp.STD_LIB=FLOW/'platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib'
work=B/f'bank_{IDX:02d}'
if work.exists(): shutil.rmtree(work)
work.mkdir(parents=True)
engine=gp.build_engine(work)
netlist=FLOW/f'results/sky130hd/{BANK}/v2final/6_final.v'
program=gp.compile_netlist(work,netlist,BANK,[],work/'compile.log')
lines=['L C sys_clk 1','L I address 9','L O data 32']
for k in range(512):
    addr=IDX*512+k
    expected=WORDS[addr] if addr<len(WORDS) else 0
    lines.append(f'I {2*k} {k:03x}')
    lines.append(f'O {2*k+1} {expected:08x}')
lines.append('E 1024')
trace=work/'trace.txt'; trace.write_text('\n'.join(lines)+'\n',encoding='ascii')
out=work/'out'; out.mkdir()
code=subprocess.call([str(engine),str(program/'program.txt'),str(program/'saifmap.txt'),str(trace),str(out),'--check-from','1'],stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
rep=json.loads((out/'gatesim.json').read_text()) if (out/'gatesim.json').exists() else {}
ok=(code==0 and rep.get('mismatched_cycles')==0 and rep.get('checked_cycles',0)>=512 and rep.get('races',0)==0)
res=dict(index=IDX,module=BANK,exit=code,ok=ok,checked_cycles=rep.get('checked_cycles'),mismatched_cycles=rep.get('mismatched_cycles'),races=rep.get('races'),first_mismatch_cycle=rep.get('first_mismatch_cycle'))
(B/f'result_{IDX:02d}.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps(res))
raise SystemExit(0 if ok else 1)
