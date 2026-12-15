#!/usr/bin/env python3
"""Build the alpha*C*V^2*f clock-network hand calculation from measured extracted cap and OpenROAD power."""
import json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
PWR = R / 'work/power-30'
OUT = R / 'work/optimization/power_handcalc.json'

# From scripts/spef_cap_stats.py --match clk on each final-view SPEF (measured 2026-12-15)
CLOCK_CAP_PF = {
    'top': dict(cap_pf=0.9846318000000001, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-top-eco/6_final.spef')),
    'q0': dict(cap_pf=129.03543165999966, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-q0-eco/6_final.spef')),
    'q1': dict(cap_pf=72.77537383000015, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/6_final.spef')),
    'q2': dict(cap_pf=100.74597884999984, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-q2-eco/6_final.spef')),
    'q3': dict(cap_pf=46.99729353999997, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457/6_final.spef')),
}
POWER_FILES = {
    'top': PWR / 'top-results/p1-seed01/power.json',
    'q0': PWR / 'final-q0/p1-seed01/power.json',
    'q1': PWR / 'p1-seed01/q1_LR/power.json',
    'q2': PWR / 'final-q2/p1-seed01/power.json',
    'q3': PWR / 'p1-seed01/q3_UR/power.json',
}


def main():
    blocks = {}
    totals = {}
    for name, p in POWER_FILES.items():
        d = json.loads(p.read_text())
        entry = {}
        for g in ('Sequential', 'Combinational', 'Clock', 'Macro', 'Pad', 'Total'):
            if g in d:
                entry[g] = {k: d[g].get(k, 0.0) * 1000.0 for k in ('internal', 'switching', 'leakage', 'total')}
        blocks[name] = dict(power_json=str(p), clock_sparams=CLOCK_CAP_PF[name], power_mw=entry)
        for g, vals in entry.items():
            t = totals.setdefault(g, dict(internal=0.0, switching=0.0, leakage=0.0, total=0.0))
            for k in t:
                t[k] += vals.get(k, 0.0)
    c_total_pf = sum(v['cap_pf'] for v in CLOCK_CAP_PF.values())
    v = 1.8
    f_hz = 100e6
    p_wire_mw = c_total_pf * 1e-12 * v * v * f_hz * 1000.0
    clk_sw_mw = totals['Clock']['switching']
    clk_int_mw = totals['Clock']['internal']
    total_mw = totals['Total']['total']
    c_eff_pf = clk_sw_mw * 1e-3 / (v * v * f_hz) * 1e12
    # SAIF clock transitions
    duration_ps = 1080030000.0
    cycles = duration_ps / 10000.0  # 10 ns period
    tc = 216006
    alpha = (tc / 2.0) / cycles
    out = dict(
        condition=dict(corner='sky130hd tt 25C 1.8V', clock_period_ns=10.0, f_hz=f_hz, voltage_v=v),
        clock_saif=dict(file=str(PWR / 'p1-seed01/q0_LL/window.saif.gz'),
                        duration_ps=duration_ps, cycles=cycles, transitions_tc=tc,
                        rising_edges=tc / 2.0, activity_alpha=alpha),
        clock_cap_pf=CLOCK_CAP_PF, total_clock_wire_cap_pf=c_total_pf,
        hand_wire_switching_mw=p_wire_mw,
        openroad_clock_switching_mw=clk_sw_mw,
        openroad_clock_internal_mw=clk_int_mw,
        openroad_clock_total_mw=totals['Clock']['total'],
        openroad_total_mw=total_mw,
        effective_clock_load_cap_pf=c_eff_pf,
        ratio_measured_switching_to_wire_only=p_wire_mw and clk_sw_mw / p_wire_mw,
        missing_effective_pin_and_internal_cap_pf=c_eff_pf - c_total_pf,
        blocks=blocks, totals_mw=totals,
    )
    OUT.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: out[k] for k in [
        'total_clock_wire_cap_pf', 'hand_wire_switching_mw', 'openroad_clock_switching_mw',
        'openroad_clock_internal_mw', 'openroad_clock_total_mw', 'openroad_total_mw',
        'effective_clock_load_cap_pf', 'ratio_measured_switching_to_wire_only']}, indent=2))


if __name__ == '__main__':
    main()
