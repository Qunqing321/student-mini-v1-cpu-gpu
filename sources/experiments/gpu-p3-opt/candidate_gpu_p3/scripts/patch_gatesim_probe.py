#!/usr/bin/env python3
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
src = (R / 'work/optimization/gatesim_debug.cpp').read_text()
needle = "    now = uint64_t(k) * 10000 + 5000; ++epoch;\n    set_net(clock_net, 1);"
insert = ("    if (k >= 54 && k <= 85) std::fprintf(stderr, "
          "\"PROBE %ld in53=%d in52=%d out84=%d out85=%d q0=%d d0=%d rdy0a=%d q1=%d d1=%d\\n\", "
          "k, int(val[53]), int(val[52]), int(val[22584]), int(val[22585]), "
          "int(val[100072]), int(val[106191]), int(val[100071]), "
          "int(val[103741]), int(val[106176]));\n")
if src.count(needle) != 1:
    raise SystemExit('needle not unique')
out = src.replace(needle, insert + needle)
(R / 'work/optimization/gatesim_probe.cpp').write_text(out)
print('wrote probe')
