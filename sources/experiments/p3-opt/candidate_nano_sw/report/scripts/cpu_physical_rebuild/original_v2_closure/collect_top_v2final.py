#!/usr/bin/env python3
from __future__ import annotations
import json, os, re, subprocess, hashlib
from pathlib import Path
ROOT = Path('/mnt/e/v2_closure')
FLOW = Path('/home/qunqing/OpenROAD-flow-scripts/flow')
OPENROAD = Path('/home/qunqing/openroad-deb/usr/bin/openroad')
TCL = Path('/mnt/d/student-mini-v1-cpu-gpu/sources/integration/student-mini/final_antenna_check.tcl')

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def main():
    results = FLOW / 'results/sky130hd/cpu_student_mini_physical_top_asic/v2final'
    logs = FLOW / 'logs/sky130hd/cpu_student_mini_physical_top_asic/v2final'
    work = ROOT / 'audit'
    work.mkdir(parents=True, exist_ok=True)
    odb = results / '6_final.odb'
    report = work / 'final_antennas.rpt'
    log = work / 'final_antenna.log'
    env = dict(os.environ, PATH='/usr/bin:/bin',
               LD_LIBRARY_PATH='/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/or-deps/usr/lib',
               TCL_LIBRARY='/home/qunqing/or-deps/usr/share/tcltk/tcl8.6',
               STUDENT_MINI_ODB=str(odb), STUDENT_MINI_ANT=str(report))
    with log.open('w') as stream:
        code = subprocess.call([str(OPENROAD), '-exit', '-no_splash', '-threads', '2', str(TCL)], env=env, stdout=stream, stderr=subprocess.STDOUT)
    text = log.read_text(errors='replace')
    match = re.findall(r'^FINAL_ANTENNA (\d+)', text, re.M)
    if code or not match:
        raise SystemExit('final antenna check failed; see ' + str(log))
    antenna = int(match[-1])
    six = json.loads((logs / '6_report.json').read_text())
    route = json.loads((logs / '5_2_route.json').read_text())
    drc = route.get('detailedroute__route__drc_errors')
    top = dict(
        status='PASS' if antenna == 0 and drc == 0 and six.get('finish__timing__setup__ws', -1) >= 0 and six.get('finish__timing__hold__ws', -1) >= 0 else 'FAIL',
        kind='candidate-nanosw-cpu-top-physical-v2final',
        flow='OpenROAD 26Q2 + ORFS 2026-05-13 + sky130hd, FLOW_VARIANT=v2final, v2 registered banks 300x300/met4 density0.25',
        setup_ws_ns=six.get('finish__timing__setup__ws'), hold_ws_ns=six.get('finish__timing__hold__ws'),
        fmax_hz=1e9 / (10.0 - six.get('finish__timing__setup__ws', 0.0)),
        drc_errors=drc, antenna_violating_nets=antenna, antenna_violating_pins=0 if antenna == 0 else None,
        instance_area_um2=six.get('finish__design__instance__area'),
        stdcells=six.get('finish__design__instance__count__stdcell'),
        die_area_um2=six.get('finish__design__die__area'), core_area_um2=six.get('finish__design__core__area'),
        power_total_vectorless=six.get('finish__power__total'),
        clock_period_ns=10, clock_hz=100_000_000, bank_instances=25, sram_instances=12,
        netlist=str(results / '6_final.v'), netlist_sha256=sha(results / '6_final.v'),
        spef_sha256=sha(results / '6_final.spef'), sdc_sha256=sha(results / '6_final.sdc'),
        def_sha256=sha(results / '6_final.def'), odb_sha256=sha(results / '6_final.odb'),
        note='Full v2 physical closure: 25 v2final registered bank physical implementations rebuilt from v2 BIOS behavioral sources (300x300/met4/0.25), top rerouted with those v2 bank abstracts, 8 antenna repair rounds (7 default + 1 upsize) to 0 antenna violations, finish regenerated 6_final.*.')
    (ROOT / 'top_physical_results_v2final.json').write_text(json.dumps(top, indent=2) + '\n')
    print(json.dumps(top, indent=2))
    return 0 if top['status'] == 'PASS' else 1

if __name__ == '__main__':
    raise SystemExit(main())
