#!/usr/bin/env python3
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
src = (R / 'inputs/sources/tools/gatesim/gatesim.cpp').read_text()
old = 'for (size_t i = 0; i < out_nets.size(); ++i) if (differs(i)) std::fprintf(mlog, " %zu:%d", i, int(cur_out[i]));'
new = 'for (size_t i = 0; i < out_nets.size(); ++i) if (differs(i)) std::fprintf(mlog, " %zu:%d/%d", i, int(cur_out[i]), int(val[out_nets[i]]));'
if src.count(old) != 1:
    raise SystemExit('pattern not found')
out = src.replace(old, new)
(R / 'work/optimization/gatesim_debug.cpp').write_text(out)
print('wrote')
