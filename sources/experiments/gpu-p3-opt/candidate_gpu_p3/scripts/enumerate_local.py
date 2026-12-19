#!/usr/bin/env python3
import json
import sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R / 'inputs/sources'))
from scripts.enumerate_vortex_sram_variants import enumerate_rams

payload = json.loads((R / 'work/rebuild/vortex.json').read_text())
rams = enumerate_rams(payload)
for (ram_type, width, depth, wren), count in sorted(rams.items()):
    kind = 'dp' if ram_type == 'VX_dp_ram_asic' else 'sp'
    print(f'{ram_type} DATAW={width} SIZE={depth} WRENW={wren} count={count} -> vortex_{kind}_{width}x{depth}_w{wren}')
print('total instances', sum(rams.values()), 'shapes', len(rams))
