#!/usr/bin/env python3
"""Build the alpha*C*V^2*f clock-network hand calculation from measured official latency-2 SPEF cap and OpenROAD power."""
import json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
E = Path('/mnt/e/planA_gate_lat2_full')
OUT = R / 'work/optimization/power_handcalc.json'

# From scripts/spef_cap_stats.py --match clk on each official latency-2 final-view SPEF (measured 2026-12-19)
CLOCK_CAP_PF = {
    'top': dict(cap_pf=0.9071187330000001, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-0bd83ac5a5f70e13/6_final.spef')),
    'q0': dict(cap_pf=96.98065266999987, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-c863e9f38d0713b6/6_final.spef')),
    'q1': dict(cap_pf=87.62466845000023, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-35f0066d46ff759a/6_final.spef')),
    'q2': dict(cap_pf=72.71622666999991, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a/6_final.spef')),
    'q3': dict(cap_pf=65.04725102999994, spef=str(R / 'work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-267adda3ab6e476a/6_final.spef')),
}
POWER_FILES = {
    'top': E / 'power_top/power/base/0000/power.json',
    'q0': E / 'power_paired3/power/base/q0/0000/power.json',
    'q1': E / 'power_paired3/power/base/q1/0000/power.json',
    'q2': E / 'power_paired3/power/base/q2/0000/power.json',
    'q3': E / 'power_paired3/power/base/q3/0000/power.json',
}
SAIF = E / 'power_paired3/saif/base/0000/q0.saif.gz'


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
    # Official latency-2 base p1-seed01 SAIF: 991,100,000 ps = 99,110 cycles; clk_i TC=198,220
    duration_ps = 991100000.0
    cycles = duration_ps / 10000.0
    tc = 198220
    alpha = (tc / 2.0) / cycles
    out = dict(
        condition=dict(corner='sky130hd tt 25C 1.8V', clock_period_ns=10.0, f_hz=f_hz, voltage_v=v),
        clock_saif=dict(file=str(SAIF),
                        duration_ps=duration_ps, cycles=cycles, transitions_tc=tc,
                        rising_edges=tc / 2.0, activity_alpha=alpha),
        clock_cap_pf=CLOCK_CAP_PF, total_clock_wire_cap_pf=c_total_pf,
        hand_wire_switching_mw=p_wire_mw,
        openroad_clock_switching_mw=clk_sw_mw,
        openroad_clock_internal_mw=clk_int_mw,
        openroad_clock_total_mw=totals['Clock']['total'],
        openroad_total_mw=total_mw,
        effective_clock_load_cap_pf=c_eff_pf,
        ratio_measured_switching_to_wire_only=clk_sw_mw / p_wire_mw,
        missing_effective_pin_and_internal_cap_pf=c_eff_pf - c_total_pf,
        blocks=blocks, totals_mw=totals,
        view='official latency-2 final views; base p1-seed01 paired3',
    )
    OUT.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: out[k] for k in [
        'total_clock_wire_cap_pf', 'hand_wire_switching_mw', 'openroad_clock_switching_mw',
        'openroad_clock_internal_mw', 'openroad_clock_total_mw', 'openroad_total_mw',
        'effective_clock_load_cap_pf', 'ratio_measured_switching_to_wire_only',
        'missing_effective_pin_and_internal_cap_pf']}, indent=2))


if __name__ == '__main__':
    main()
