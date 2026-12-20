from pathlib import Path
import hashlib
R=Path('/mnt/e/v2_closure')
flow=Path('/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd')
bad=[]; missing=[]
for i in range(25):
    n=f'student_mini_cpu_rom_bank_{i:02d}'
    ex=(R/'bank_logs'/f'{n}.exit')
    if not ex.exists() or ex.read_text().strip()!='0': bad.append((i,ex.read_text().strip() if ex.exists() else None))
    d=flow/n/'v2final'
    for f in ['6_final.odb','6_final.sdc','6_final.spef','6_final.v','6_final.def','6_final.gds','6_1_merged.gds',f'{n}.lef',f'{n}_typ.lib']:
        if not (d/f).is_file(): missing.append((i,f))
print('bad exit',bad)
print('missing',missing[:20],'count',len(missing))
# verify sizes
tot=sum((flow/f'student_mini_cpu_rom_bank_{i:02d}'/'v2final'/'6_final.odb').stat().st_size for i in range(25) if (flow/f'student_mini_cpu_rom_bank_{i:02d}'/'v2final'/'6_final.odb').exists())
print('total odb bytes',tot)
