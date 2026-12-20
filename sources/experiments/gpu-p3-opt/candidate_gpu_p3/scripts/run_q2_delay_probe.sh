#!/usr/bin/env bash
# Run the q2 final-view OpenSTA arrival/fields probe used by scripts/gpu_elmore_q2.py.
set -euo pipefail
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$R"
source scripts/env.sh
"$STA" -exit -no_splash scripts/q2_delay_probe.tcl > work/optimization/q2_delay_probe.run.log 2>&1
echo "q2 probe complete: work/optimization/q2_net_endpoint_fields.rpt"
