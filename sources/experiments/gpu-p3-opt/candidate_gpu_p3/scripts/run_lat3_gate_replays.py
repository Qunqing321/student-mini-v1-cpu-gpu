#!/usr/bin/env python3
"""Replay latency3 activity port traces against the fixed logical-top gatesim program."""
import argparse, concurrent.futures, json, sys, time
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import (gpu_rule, replay, reset_release_cycle, trace_layout,
                                             write_qualifiers)


def one(which, ordinal, traces, engine, program, out_root, timeout):
    trace = traces / which / 'runs' / f'{ordinal:04d}-c0' / 'port-trace.txt'
    out = out_root / f'{which}-{ordinal:04d}'
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    begin = reset_release_cycle(trace, 'rst_ni')
    qualify = out / 'qualify.txt'
    write_qualifiers(qualify, trace_layout(trace), gpu_rule)
    t0 = time.monotonic()
    sim = replay(engine, program, trace, out, timeout, begin_cycle=begin, qualify=qualify, check_from=begin)
    sec = time.monotonic() - t0
    rec = dict(which=which, ordinal=ordinal, trace=str(trace), seconds=sec, begin_cycle=begin,
               cycles=sim.get('cycles'), checked_cycles=sim.get('checked_cycles'),
               mismatched_cycles=sim.get('mismatched_cycles'), races=sim.get('races'),
               macro_read_write_conflicts=sim.get('macro_read_write_conflicts'),
               windows=sim.get('windows'), gatesim_json=sim)
    (out / 'replay_record.json').write_text(json.dumps(rec, indent=2) + '\n')
    print(f'{which} {ordinal}: exact checked={sim.get("checked_cycles")} mismatched={sim.get("mismatched_cycles")} '
          f'races={sim.get("races")} seconds={sec:.1f}', flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--traces', type=Path, default=R / 'work/optimization/activity_lat3_traces')
    ap.add_argument('--engine', type=Path, default=R / 'work/optimization/gate_power_fixed2/gatesim')
    ap.add_argument('--program', type=Path, default=R / 'work/optimization/gate_power_fixed2/program')
    ap.add_argument('--out', type=Path, default=R / 'work/optimization/gate_lat3_replay')
    ap.add_argument('--jobs', nargs='+', default=['base:0', 'cand:0', 'base:330', 'cand:330',
                                                   'base:660', 'cand:660', 'base:710', 'cand:710'])
    ap.add_argument('--parallel', type=int, default=4)
    ap.add_argument('--timeout', type=int, default=7200)
    args = ap.parse_args()
    tasks = []
    for item in args.jobs:
        w, o = item.split(':')
        tasks.append((w, int(o)))
    args.out.mkdir(parents=True, exist_ok=True)
    results, errors = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as ex:
        futs = {ex.submit(one, w, o, args.traces, args.engine, args.program, args.out, args.timeout): (w, o)
                for w, o in tasks}
        for fut in concurrent.futures.as_completed(futs):
            w, o = futs[fut]
            try:
                results.append(fut.result())
            except Exception as e:
                errors.append(dict(which=w, ordinal=o, error=str(e)))
                print(f'ERROR {w} {o}: {e}', flush=True)
    results.sort(key=lambda r: (r['which'], r['ordinal']))
    (args.out / 'summary.json').write_text(json.dumps(dict(results=results, errors=errors), indent=2) + '\n')
    if errors:
        raise SystemExit(f'{len(errors)} replay(s) failed or mismatched')
    print('all exact:', len(results))


if __name__ == '__main__':
    main()
