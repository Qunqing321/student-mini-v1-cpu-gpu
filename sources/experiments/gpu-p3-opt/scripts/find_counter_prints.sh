#!/usr/bin/env bash
echo "== cout DCACHE/MEMORY"
grep -rn 'DCACHE\|MEMORY' /mnt/d/open-soc-ai-labs-vortex/sim/rtlsim/processor.cpp /mnt/d/open-soc-ai-labs-vortex/sim/rtlsim/*.cpp /mnt/d/open-soc-ai-labs-vortex/sim/common/*.cpp 2>/dev/null | grep -i 'cout\|printf\|perf\|mpm' | head -30
echo "== mpm"
grep -rn 'mpm\|MPM' /mnt/d/open-soc-ai-labs-vortex/sim/rtlsim /mnt/d/open-soc-ai-labs-vortex/sim/common 2>/dev/null | head -30
echo "== perf strings"
grep -rn 'instrs=\|cycles=\|IPC=' /mnt/d/open-soc-ai-labs-vortex/sim 2>/dev/null | head -10
