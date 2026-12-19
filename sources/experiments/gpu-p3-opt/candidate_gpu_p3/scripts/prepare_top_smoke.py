#!/usr/bin/env python3
import gzip, json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
for i in range(4):
    q = f'q{i}'
    src = R / 'inputs' / 'block-configs' / q
    dst = R / 'inputs' / 'baseline-blocks' / q
    (dst / 'abstract').mkdir(parents=True, exist_ok=True)
    for name in [f'vortex_physical_top_q{i}.lef', f'vortex_physical_top_q{i}_typ.lib']:
        with gzip.open(src / 'abstract' / (name + '.gz'), 'rb') as f:
            (dst / 'abstract' / name).write_bytes(f.read())
    with gzip.open(R / 'inputs' / '..' / '..' / 'student-mini-v1-cpu-gpu' / 'physical' / 'gpu' / f'vortex_physical_top_q{i}' / '6_final.v.gz', 'rb') as f:
        (dst / '6_final.v').write_bytes(f.read())
    done = {
        'status': 'PLATFORM_PHYSICAL_ROUTE_STAGE_PASS',
        'platform': 'gpu-block',
        'result_directory': str(dst),
        'abstract': {
            'lef': str(dst / 'abstract' / f'vortex_physical_top_q{i}.lef'),
            'lib': str(dst / 'abstract' / f'vortex_physical_top_q{i}_typ.lib'),
        },
        'max_routing_layer': 'met4',
    }
    (dst / 'completion.json').write_text(json.dumps(done, indent=2) + '\n')
    print(dst / 'completion.json')
