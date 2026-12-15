#!/usr/bin/env python3
"""Recover a GPU block from an existing global-route database.

Recipe validated on q0:
  fresh detailed route with repair_antennas before routing -> default antenna
  rounds -> split for the last net -> finish -> OpenRCX -> abstract -> audit.
"""
from __future__ import annotations
import argparse, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
ORFS = Path('/home/qunqing/orfs-aabf2a/flow')
OPENROAD = R / 'scripts' / 'openroad'
YOSYS = Path('/home/qunqing/oss-cad-suite/bin/yosys')
STD = Path('/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib')
JEMALLOC = Path('/usr/lib/x86_64-linux-gnu/libjemalloc.so.2')
sys.path.insert(0, str(R))
from scripts.student_mini import sha

def run(cmd, log, env=None, timeout=6 * 3600, cwd=None):
    with log.open('a') as f:
        return subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=timeout).returncode

def make_cmd(config, variant, workhome, target):
    return ['make', '-C', str(ORFS), f'DESIGN_CONFIG={config}', f'FLOW_VARIANT={variant}', 'NUM_CORES=8',
            f'WORK_HOME={workhome}', f'OPENROAD_EXE={OPENROAD}', f'YOSYS_EXE={YOSYS}',
            f'COURSE_ROOT={R}', 'GDS_FINAL_FILE=', str(target)]

def antenna_env(results, reports, image, out, drc, ant, extra=None):
    env = dict(os.environ, STUDENT_MINI_ODB=str(image), STUDENT_MINI_OUT=str(out),
               STUDENT_MINI_DRC=str(drc), STUDENT_MINI_ANT=str(ant), STUDENT_MINI_MAX_LAYER='met4',
               LD_PRELOAD=str(JEMALLOC), PATH='/usr/bin:/bin')
    if extra: env.update(extra)
    return env

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--results', type=Path, required=True)
    ap.add_argument('--reports', type=Path, required=True)
    ap.add_argument('--design', required=True)
    ap.add_argument('--variant', required=True)
    ap.add_argument('--expected-macros', type=int, required=True)
    ap.add_argument('--libs', required=True)
    ap.add_argument('--make-grt', action='store_true')
    ap.add_argument('--route-odb', type=Path,
                    help='start antenna/finish from this already-detailed-routed ODB instead of a fresh route')
    ap.add_argument('--rounds', type=int, default=8)
    ap.add_argument('--antenna-modes', default='default,split',
                    help='comma-separated antenna repair modes to try in order: '
                         'default,diode,jumper,split,near (default: default,split)')
    args = ap.parse_args()
    run_dir = args.run.resolve(); results = args.results.resolve(); reports = args.reports.resolve()
    reports.mkdir(parents=True, exist_ok=True)
    workhome = R / 'work' / 'orfs'
    config = run_dir / 'config.mk'
    grt = results / '5_1_grt.odb'
    log = run_dir / 'recovery.log'
    if args.route_odb:
        if not args.route_odb.is_file():
            raise SystemExit(f'missing route ODB {args.route_odb}')
        shutil.copyfile(args.route_odb, results / '5_2_route.odb')
    else:
        if args.make_grt and not grt.is_file():
            print('making 5_1_grt', flush=True)
            code = run(make_cmd(config, args.variant, workhome, grt), log)
            if code or not grt.is_file():
                raise SystemExit('grt failed')
        if not grt.is_file():
            raise SystemExit('missing 5_1_grt.odb')
        # fresh detailed route with antenna repair before routing
        fresh = results / '5_2_route.fresh.odb'
        drc = reports / '5_route_drc.fresh.rpt'
        maze = results / 'maze.fresh.log'
        ant = reports / 'drt_antennas.fresh.log'
        env = antenna_env(results, reports, grt, fresh, drc, ant)
        env['STUDENT_MINI_MAZE'] = str(maze)
        # detail_route_antenna_fresh.tcl expects the antenna path in STUDENT_MINI_ANT
        code = run([str(OPENROAD), '-exit', '-no_splash', '-threads', '1',
                    str(R / 'integration/student-mini/detail_route_antenna_fresh.tcl')], log, env=env, timeout=12 * 3600)
        if code or not fresh.is_file():
            raise SystemExit('fresh route failed')
        shutil.copyfile(fresh, results / '5_2_route.odb')
    # antenna rounds; default until 1, then split
    for r in range(1, args.rounds + 1):
        accepted = None
        mode_map = {'default': '', 'diode': 'diode', 'jumper': 'jumper', 'split': 'split', 'near': 'near'}
        requested = [mode_map[m.strip()] for m in args.antenna_modes.split(',') if m.strip() in mode_map]
        if not requested:
            requested = ['']
        modes = requested if r < args.rounds else requested + ['split']
        for mode in modes:
            script = R / 'integration/student-mini' / ('antenna_round_near.tcl' if mode == 'near' else 'antenna_round.tcl')
            suffix = f'-{mode}' if mode else ''
            out = results / f'5_2_route.anta{r}{suffix}.odb'
            drc = reports / f'5_route_drc.anta{r}{suffix}.rpt'
            ant = reports / f'drt_antennas.anta{r}{suffix}.log'
            env = antenna_env(results, reports, results / '5_2_route.odb', out, drc, ant,
                              {'STUDENT_MINI_ANTENNA_MODE': mode})
            log_r = run_dir / f'anta{r}{suffix}.log'
            code = run([str(OPENROAD), '-exit', '-no_splash', '-threads', '1', str(script)],
                       log_r, env=env, timeout=12 * 3600)
            text = log_r.read_text(errors='replace')
            if 'STUDENT_MINI_ANTENNA_ROUND_SKIPPED' in text:
                # the input route already has antenna 0: keep it unchanged
                accepted = (0, None)
                break
            a = re.findall(r'^STUDENT_MINI_ANTENNA_AFTER (\d+)$', text, re.M)
            v = re.findall(r'Number of violations = (\d+)', text)
            if code or not a or not v:
                continue
            after, drc_n = int(a[-1]), int(v[-1])
            if drc_n == 0 and (accepted is None or after < accepted[0]):
                accepted = (after, out)
            if after == 0:
                break
        if accepted is None:
            # a stubborn last net: try the split and near modes from the same image
            for mode in ('split', 'near'):
                script = R / 'integration/student-mini' / ('antenna_round_near.tcl' if mode == 'near' else 'antenna_round.tcl')
                out = results / f'5_2_route.anta{r}-{mode}.odb'
                drc = reports / f'5_route_drc.anta{r}-{mode}.rpt'
                ant = reports / f'drt_antennas.anta{r}-{mode}.log'
                env = antenna_env(results, reports, results / '5_2_route.odb', out, drc, ant,
                                  {'STUDENT_MINI_ANTENNA_MODE': mode})
                log_r = run_dir / f'anta{r}-{mode}.log'
                code = run([str(OPENROAD), '-exit', '-no_splash', '-threads', '1', str(script)],
                           log_r, env=env, timeout=12 * 3600)
                text = log_r.read_text(errors='replace')
                a = re.findall(r'^STUDENT_MINI_ANTENNA_AFTER (\d+)$', text, re.M)
                v = re.findall(r'Number of violations = (\d+)', text)
                if code or not a or not v:
                    continue
                after, drc_n = int(a[-1]), int(v[-1])
                if drc_n == 0 and (accepted is None or after < accepted[0]):
                    accepted = (after, out)
                if after == 0:
                    break
        if accepted is None:
            raise SystemExit(f'no zero-DRC antenna result in round {r}')
        if accepted[1] is not None:
            shutil.copyfile(accepted[1], results / '5_2_route.odb')
        print(f'round {r}: antenna {accepted[0]}', flush=True)
        if accepted[0] == 0:
            break
    else:
        raise SystemExit('antenna not zero')
    # finish (6_report may fail on OpenROAD 26Q2; final files are written first)
    run(make_cmd(config, args.variant, workhome, results / '6_final.odb') if False else
        ['make', '-C', str(ORFS), f'DESIGN_CONFIG={config}', f'FLOW_VARIANT={args.variant}', 'NUM_CORES=8',
         f'WORK_HOME={workhome}', f'OPENROAD_EXE={OPENROAD}', f'YOSYS_EXE={YOSYS}',
         f'COURSE_ROOT={R}', 'GDS_FINAL_FILE=', 'finish'], run_dir / 'finish.log')
    for name in ('6_final.v', '6_final.def', '6_final.sdc', '6_final.odb'):
        if not (results / name).is_file():
            raise SystemExit(f'missing {name}')
    # OpenRCX
    env = dict(os.environ, STUDENT_MINI_LIBS=args.libs, STUDENT_MINI_ODB=str(results / '6_final.odb'),
               STUDENT_MINI_SPEF=str(results / '6_final.spef'),
               STUDENT_MINI_PLATFORM_DIR=str(ORFS / 'platforms/sky130hd'), PATH='/usr/bin:/bin')
    code = run([str(OPENROAD), '-exit', '-no_splash', '-threads', '2',
                str(R / 'integration/student-mini/extract_spef_26q2.tcl')], run_dir / 'extract_spef.log', env=env, timeout=3600)
    if code or not (results / '6_final.spef').is_file():
        raise SystemExit('SPEF extraction failed')
    # abstract views
    code = run(['make', '-C', str(ORFS), f'DESIGN_CONFIG={config}', f'FLOW_VARIANT={args.variant}', 'NUM_CORES=8',
                f'WORK_HOME={workhome}', f'OPENROAD_EXE={OPENROAD}', f'YOSYS_EXE={YOSYS}',
                f'COURSE_ROOT={R}', 'GDS_FINAL_FILE=', 'do-generate_abstract'], run_dir / 'abstract.log')
    if code:
        raise SystemExit('abstract failed')
    # audit and completion
    code = subprocess.call([sys.executable, str(R / 'scripts/audit_block.py'), '--work', str(run_dir),
                            '--results', str(results), '--reports', str(reports), '--design', args.design,
                            '--variant', args.variant, '--expected-macros', str(args.expected_macros),
                            '--antenna', '0', '--config', str(config)])
    print('audit exit', code, flush=True)

if __name__ == '__main__':
    main()
