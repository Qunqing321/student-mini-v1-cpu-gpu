import argparse, json, sys
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import power, sanitize_macro_libs
from scripts.run_power_new import libs_from_config

ap = argparse.ArgumentParser()
ap.add_argument('block', choices=['q0', 'q2'])
args = ap.parse_args()
V = {'q0': 'student-mini-gpu-block-final-q0-eco', 'q2': 'student-mini-gpu-block-final-q2-eco'}[args.block]
D = {'q0': 'vortex_physical_top_q0', 'q2': 'vortex_physical_top_q2'}[args.block]
RES = R/'work/orfs/results/sky130hd'/D/V
OUT = R/'work/power-30'/f'final-{args.block}'
OUT.mkdir(parents=True, exist_ok=True)
libs, removed = sanitize_macro_libs(libs_from_config(RES/'config.mk'), OUT/'libs')
print('removed internal_power groups', removed, flush=True)
workloads = [f'p{o}-seed{s:02d}' for o in (1, 2, 3) for s in range(1, 11)]
scope = f'vortex_physical_top_{args.block}'
sub = {'q0': 'q0_LL', 'q2': 'q2_UL'}[args.block]
results = {}
for start in range(0, len(workloads), 10):
    batch = workloads[start:start+10]
    items = []
    for w in batch:
        d = OUT/w
        d.mkdir(parents=True, exist_ok=True)
        items.append((R/'work/power-30'/w/sub/'window.saif.gz', d))
    logs = OUT/f'power.batch{start//10:02d}.log'
    if logs.exists():
        logs.unlink()
    r = power(RES/'6_final.odb', RES/'6_final.sdc', RES/'6_final.spef', libs, scope, items, logs)
    for w, x in zip(batch, r):
        results[w] = x
    print(args.block, 'batch', start//10, 'done', flush=True)
(OUT/'records.json').write_text(json.dumps(results, indent=2)+'\n')
print(json.dumps({w: round(results[w]['total_mw'], 3) for w in list(results)[:3]}, indent=1))
