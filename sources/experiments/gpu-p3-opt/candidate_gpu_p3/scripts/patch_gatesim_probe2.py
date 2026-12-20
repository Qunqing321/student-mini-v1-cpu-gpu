#!/usr/bin/env python3
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
src = (R / 'work/optimization/gatesim_debug.cpp').read_text()
needle = "    now = uint64_t(k) * 10000 + 5000; ++epoch;\n    set_net(clock_net, 1);"
insert = ("    if (k >= 50 && k <= 85) std::fprintf(stderr, "
          "\"GATEPROBE %ld start=%d kmu=%d aw0=%d aw1=%d awc0=%d awc1=%d if0=%d if1=%d if2=%d cin=%d%d%d%d reqfire=%d q0=%d q1=%d\\n\", "
          "k, int(val[162456]), int(val[480449]), int(val[576162]), int(val[477073]), "
          "int(val[483934]), int(val[483936]), int(val[136866]), int(val[106972]), int(val[106973]), "
          "int(val[482114]), int(val[482108]), int(val[482103]), int(val[482101]), "
          "int(val[5621]), int(val[100072]), int(val[103741]));\n")
if src.count(needle) != 1:
    raise SystemExit('needle not unique')
out = src.replace(needle, insert + needle)
(R / 'work/optimization/gatesim_probe2.cpp').write_text(out)
print('wrote probe2')
