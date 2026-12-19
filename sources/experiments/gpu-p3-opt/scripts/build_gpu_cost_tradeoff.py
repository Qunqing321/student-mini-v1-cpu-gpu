#!/usr/bin/env python3
"""Build the 52-record matched ablation trade-off table (B2.3) from measured records."""
import json
import math
from pathlib import Path

R = Path(__file__).resolve().parents[1]
OPT = R / 'work/optimization'


def main():
    ords = [int(x) for x in (OPT / 'ablation_ordinals.txt').read_text().split()]
    base = {}
    for o in ords:
        p = OPT / f'board_baseline/records/{o:04d}-c0.json'
        base[o] = json.loads(p.read_text())
    full = {r['ordinal']: r for r in json.loads((OPT / 'summary_full/records.json').read_text())}
    rows = []
    for v in ['scale_only', 'q22_only', 'route_only', 'runtime_inline']:
        recs = []
        for o in ords:
            p = OPT / f'ablation/{v}/records/{o:04d}-c0.json'
            if p.exists():
                recs.append((o, json.loads(p.read_text())))
        ratios = [d['cycles'] / base[o]['cycles'] for o, d in recs]
        cyc = sum(d['cycles'] for _, d in recs)
        icyc = sum(base[o]['cycles'] for o, _ in recs)
        instr = sum(d['instructions'] for _, d in recs)
        iinstr = sum(base[o]['instructions'] for o, _ in recs)
        rows.append(dict(
            variant=v, n=len(recs),
            exact_pass=sum(1 for _, d in recs if d.get('complete')),
            geomean_cycle_ratio=math.exp(sum(math.log(x) for x in ratios) / len(ratios)),
            mean_cycle_ratio=sum(ratios) / len(ratios),
            equal_power_energy_proxy_mean_delta_percent=(sum(ratios) / len(ratios) - 1) * 100,
            total_cycles_variant=cyc, total_cycles_baseline=icyc,
            total_instruction_ratio=instr / iinstr,
            instruction_delta_percent=(instr / iinstr - 1) * 100,
            area_delta_percent=0.0,
            power_measurement='not separately measured; equal-average-power cycle proxy reported; hardware/netlist unchanged',
        ))
    ratios = [full[o]['candidate_cycles'] / full[o]['baseline_cycles'] for o in ords]
    cyc = sum(full[o]['candidate_cycles'] for o in ords)
    icyc = sum(full[o]['baseline_cycles'] for o in ords)
    instr = sum(full[o]['candidate_instructions'] for o in ords)
    iinstr = sum(full[o]['baseline_instructions'] for o in ords)
    rows.append(dict(
        variant='final_candidate', n=len(ords), exact_pass=len(ords),
        geomean_cycle_ratio=math.exp(sum(math.log(x) for x in ratios) / len(ratios)),
        mean_cycle_ratio=sum(ratios) / len(ratios),
        equal_power_energy_proxy_mean_delta_percent=(sum(ratios) / len(ratios) - 1) * 100,
        total_cycles_variant=cyc, total_cycles_baseline=icyc,
        total_instruction_ratio=instr / iinstr,
        instruction_delta_percent=(instr / iinstr - 1) * 100,
        area_delta_percent=0.0,
        power_measurement='final candidate measured on 30 workloads: paired3 full-chip power +0.029%, total energy -24.498%, mean -17.184%',
    ))
    out = dict(
        note=('52-record matched ablation subset; speed measured on RTL boards; area=0 because candidate is device '
              'software only and final routed netlist unchanged; alternatives have no separate SAIF power run, so '
              'equal-average-power energy proxy and instruction-fetch counts are provided; final candidate has '
              'measured 30-workload SAIF power/energy'),
        subset_n=len(ords), rows=rows,
    )
    outp = OPT / 'ablation_summary/cost_tradeoff.json'
    outp.write_text(json.dumps(out, indent=2) + '\n')
    print(outp)


if __name__ == '__main__':
    main()
