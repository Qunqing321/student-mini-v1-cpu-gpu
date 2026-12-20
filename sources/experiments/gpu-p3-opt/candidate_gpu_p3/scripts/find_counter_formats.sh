#!/usr/bin/env bash
grep -rn 'DCACHE' /mnt/d/open-soc-ai-labs-vortex/sim/rtlsim /mnt/d/open-soc-ai-labs-vortex/sim 2>/dev/null | head -20
echo "=== MEMORY"
grep -rn 'MEMORY' /mnt/d/open-soc-ai-labs-vortex/sim/rtlsim /mnt/d/open-soc-ai-labs-vortex/sim 2>/dev/null | head -20
echo "=== PERF"
grep -rn 'PERF:' /mnt/d/open-soc-ai-labs-vortex/sim/rtlsim /mnt/d/open-soc-ai-labs-vortex/sim 2>/dev/null | head -20
