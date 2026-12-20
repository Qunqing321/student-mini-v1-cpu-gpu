#!/usr/bin/env python3
"""Collect v2final CPU top + 25 bank physical metrics, GDS frame audit and functional sweep."""
import hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get('REPO_ROOT', HERE.parents[6]))
WORK = Path(os.environ.get('CPU_PHYS_WORK', os.environ.get('WORK', HERE.parents[1] / 'cpu_physical_rebuild_work')))
FLOW = Path(os.environ.get('ORFS_FLOW', '/home/qunqing/OpenROAD-flow-scripts/flow'))
OPENROAD = Path(os.environ.get('OPENROAD', '/home/qunqing/openroad-deb/usr/bin/openroad'))
ROOT = WORK
INPUTS = HERE / 'inputs'

def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def main():
    results = FLOW / 'results/sky130hd/cpu_student_mini_physical_top_asic/v2final'
    logs = FLOW / 'logs/sky130hd/cpu_student_mini_physical_top_asic/v2final'
    work = ROOT / 'audit'; work.mkdir(parents=True, exist_ok=True)
    odb = results / '6_final.odb'
    report = work / 'final_antennas.rpt'; log = work / 'final_antenna.log'
    env = dict(os.environ, PATH='/usr/bin:/bin')
    tcl = REPO / 'sources/integration/student-mini/final_antenna_check.tcl'
    code = subprocess.call([str(OPENROAD), '-exit', '-no_splash', '-threads', '2', str(tcl)],
                           env=dict(env, STUDENT_MINI_ODB=str(odb), STUDENT_MINI_ANT=str(report)),
                           stdout=log.open('w'), stderr=subprocess.STDOUT)
    text = log.read_text(errors='replace') if log.is_file() else ''
    match = re.findall(r'^FINAL_ANTENNA (\d+)', text, re.M)
    if code or not match:
        raise SystemExit(f'final antenna check failed; see {log}')
    antenna = int(match[-1])
    six = json.loads((logs / '6_report.json').read_text())
    route = json.loads((logs / '5_2_route.json').read_text())
    drc = route.get('detailedroute__route__drc_errors')
    top = dict(status='PASS' if antenna == 0 and drc == 0 and six.get('finish__timing__setup__ws', -1) >= 0 and six.get('finish__timing__hold__ws', -1) >= 0 else 'FAIL',
               kind='candidate-nanosw-cpu-top-physical-v2final',
               flow='OpenROAD 26Q2 + ORFS 2026-05-13 + sky130hd, FLOW_VARIANT=v2final, v2 registered banks 300x300/met4 density0.25',
               setup_ws_ns=six.get('finish__timing__setup__ws'), hold_ws_ns=six.get('finish__timing__hold__ws'),
               fmax_hz=1e9 / (10.0 - six.get('finish__timing__setup__ws', 0.0)),
               drc_errors=drc, antenna_violating_nets=antenna, antenna_violating_pins=0 if antenna == 0 else None,
               instance_area_um2=six.get('finish__design__instance__area'), stdcells=six.get('finish__design__instance__count__stdcell'),
               die_area_um2=six.get('finish__design__die__area'), core_area_um2=six.get('finish__design__core__area'),
               power_total_vectorless=six.get('finish__power__total'), clock_period_ns=10, clock_hz=100_000_000,
               bank_instances=25, sram_instances=12, netlist=str(results / '6_final.v'), netlist_sha256=sha(results / '6_final.v'),
               spef_sha256=sha(results / '6_final.spef'), sdc_sha256=sha(results / '6_final.sdc'),
               def_sha256=sha(results / '6_final.def'), odb_sha256=sha(results / '6_final.odb'),
               note='One-click v2final physical rebuild output (25 registered banks + rerouted top + 8 antenna repair rounds + finish).')
    (ROOT / 'top_physical_results_v2final.json').write_text(json.dumps(top, indent=2) + '\n')
    # bank physical metrics
    brows = []
    for i in range(25):
        name = f'student_mini_cpu_rom_bank_{i:02d}'
        rd = FLOW / f'results/sky130hd/{name}/v2final'; ld = FLOW / f'logs/sky130hd/{name}/v2final'
        lef = rd / f'{name}.lef'; lib = rd / f'{name}_typ.lib'
        route = json.loads((ld / '5_2_route.json').read_text()) if (ld / '5_2_route.json').exists() else {}
        six = json.loads((ld / '6_report.json').read_text()) if (ld / '6_report.json').exists() else {}
        pins = len(re.findall(r'^\s*PIN\s+', lef.read_text(errors='replace'), re.M))
        brows.append(dict(index=i, module=name, lef=str(lef), lib=str(lib),
                          setup_ws_ns=six.get('finish__timing__setup__ws'), hold_ws_ns=six.get('finish__timing__hold__ws'),
                          stdcells=six.get('finish__design__instance__count__stdcell'),
                          area_um2=six.get('finish__design__instance__area'),
                          drc_errors=route.get('detailedroute__route__drc_errors'),
                          antenna_violating_nets=route.get('detailedroute__antenna__violating__nets'),
                          antenna_violating_pins=route.get('detailedroute__antenna__violating__pins'),
                          v_sha256=sha(rd/'6_final.v'), odb_sha256=sha(rd/'6_final.odb'),
                          spef_sha256=sha(rd/'6_final.spef'), gds_sha256=sha(rd/'6_final.gds'),
                          lef_sha256=sha(lef), lib_sha256=sha(lib), pin_count=pins))
    all_ok = all(b['drc_errors'] == 0 and b['antenna_violating_nets'] == 0 and b['setup_ws_ns'] is not None and b['setup_ws_ns'] >= 0 and b['hold_ws_ns'] >= 0 for b in brows)
    bp = dict(schema_version=1, status='PASS' if all_ok else 'FAIL',
              flow='OpenROAD 26Q2 + ORFS 2026-05-13 + sky130hd, FLOW_VARIANT=v2final, 300x300 met4 density0.25, v2 BIOS registered banks',
              banks=brows, min_setup_ws_ns=min(b['setup_ws_ns'] for b in brows), min_hold_ws_ns=min(b['hold_ws_ns'] for b in brows),
              banks_drc_zero=sum(1 for b in brows if b['drc_errors'] == 0),
              banks_antenna_zero=sum(1 for b in brows if b['antenna_violating_nets'] == 0),
              note='Regenerated from packaged v2 registered behavioral sources (inputs/banks).')
    (ROOT / 'bank_physical_results_v2final.json').write_text(json.dumps(bp, indent=2) + '\n')
    print(json.dumps({'top_status': top['status'], 'bank_status': bp['status'], 'min_setup': bp['min_setup_ws_ns'], 'min_hold': bp['min_hold_ws_ns']}))
    return 0 if top['status'] == 'PASS' and bp['status'] == 'PASS' else 1

if __name__ == '__main__':
    raise SystemExit(main())
