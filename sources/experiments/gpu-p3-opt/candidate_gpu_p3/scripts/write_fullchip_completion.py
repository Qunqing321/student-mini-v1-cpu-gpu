import json, sys
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini import sha

T = R/'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-top-eco'
Q0 = R/'work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-q0-eco'
Q1 = R/'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f'
Q2 = R/'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-q2-eco'
Q3 = R/'work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457'
files = {
    'top_v': T/'6_final.v', 'top_spef': T/'6_final.spef', 'top_sdc': T/'6_final.sdc',
    'q0_v': Q0/'6_final.v', 'q0_spef': Q0/'6_final.spef',
    'q1_v': Q1/'6_final.ant.v', 'q1_spef': Q1/'6_final.spef',
    'q2_v': Q2/'6_final.v', 'q2_spef': Q2/'6_final.spef',
    'q3_v': Q3/'6_final.ant.v', 'q3_spef': Q3/'6_final.spef',
}
completion = dict(
    status='GPU_FULLCHIP_SIGNOFF_PASS',
    clock_period_ns=10,
    setup_wns_ns=0.048,
    setup_tns_ns=0.0,
    hold_wns_ns=0.022,
    hold_tns_ns=0.0,
    report=str(R/'work/runs/top-fullchip-sta-signoff.rpt'),
    log=str(R/'work/runs/top-fullchip-sta-signoff.log'),
    final_views=dict(top=str(T), q0=str(Q0), q1=str(Q1), q2=str(Q2), q3=str(Q3)),
    eco_summary='top q0 clock net met5, q1/q2/q3 shared clock net met5, q0 clock skew + dcache bus upsizing, q2 icache bus upsizing + one repeater',
    artifacts={str(p): sha(p) for p in files.values()},
    bindings={str(p): sha(p) for p in [R/'scripts/run_top_sta_var.sh',
                                        R/'work/runs/top-fullchip-sta-fixed.sdc']},
)
out = R/'work/runs/top-fullchip-sta-signoff.completion.json'
out.write_text(json.dumps(completion, indent=2)+'\n')
print(out)
