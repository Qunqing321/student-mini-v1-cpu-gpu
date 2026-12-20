#!/usr/bin/env python3
"""Sweep all 25 v2final routed bank gate netlists over 512 words against sim_rom.init."""
import json, os, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
CAND = Path(os.environ.get('CAND', HERE.parents[2]))
REPO = Path(os.environ.get('REPO_ROOT', HERE.parents[6]))
SOURCES = REPO / 'sources'
sys.path.insert(0, str(SOURCES)); sys.path.insert(0, str(SOURCES / 'shared/python'))
import scripts.student_mini_gate_power as gp
WORK = Path(os.environ.get('CPU_PHYS_WORK', os.environ.get('WORK', HERE.parent / 'cpu_physical_rebuild_work')))
FLOW = Path(os.environ.get('ORFS_FLOW', '/home/qunqing/OpenROAD-flow-scripts/flow'))
OUT = WORK / 'bank_sweep'; OUT.mkdir(parents=True, exist_ok=True)
ROM = CAND / 'report/repro_assets/sim_rom.init'
if not ROM.is_file():
    ROM = Path('/mnt/e/sram_uarthack/rtl_v2/sim_rom.init')
words = [int(x, 16) for x in ROM.read_text().split()]
gp.STD_LIB = FLOW / 'platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib'
results = []
for idx in range(25):
    bank = f'student_mini_cpu_rom_bank_{idx:02d}'
    work = OUT / f'bank_{idx:02d}'
    if work.exists(): shutil.rmtree(work)
    work.mkdir(parents=True)
    engine = gp.build_engine(work)
    netlist = FLOW / f'results/sky130hd/{bank}/v2final/6_final.v'
    program = gp.compile_netlist(work, netlist, bank, [], work / 'compile.log')
    lines = ['L C sys_clk 1', 'L I address 9', 'L O data 32']
    for k in range(512):
        addr = idx * 512 + k
        expected = words[addr] if addr < len(words) else 0
        lines.append(f'I {2*k} {k:03x}')
        lines.append(f'O {2*k+1} {expected:08x}')
    lines.append('E 1024')
    trace = work / 'trace.txt'; trace.write_text('\n'.join(lines) + '\n', encoding='ascii')
    out = work / 'out'; out.mkdir()
    code = subprocess.call([str(engine), str(program / 'program.txt'), str(program / 'saifmap.txt'), str(trace), str(out), '--check-from', '1'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    rep = json.loads((out / 'gatesim.json').read_text()) if (out / 'gatesim.json').exists() else {}
    ok = code == 0 and rep.get('mismatched_cycles') == 0 and rep.get('checked_cycles', 0) >= 512 and rep.get('races', 0) == 0
    results.append(dict(index=idx, module=bank, ok=ok, checked_cycles=rep.get('checked_cycles'),
                        mismatched_cycles=rep.get('mismatched_cycles'), races=rep.get('races')))
summary = dict(status='PASS' if all(r['ok'] for r in results) else 'FAIL', banks=25,
               total_words=25 * 512, mismatched_cycles=sum(r['mismatched_cycles'] or 0 for r in results), results=results)
(WORK / 'bank_functional_sweep_v2final.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps({'status': summary['status'], 'banks': 25, 'mismatched_cycles': summary['mismatched_cycles']}))
raise SystemExit(0 if summary['status'] == 'PASS' else 1)
