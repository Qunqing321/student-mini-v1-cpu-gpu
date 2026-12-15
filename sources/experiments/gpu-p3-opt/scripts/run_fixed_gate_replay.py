#!/usr/bin/env python3
"""Replay one activity-trace port trace on the fixed-top gatesim program and report timing."""
import argparse
import json
import time
from pathlib import Path
import sys

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R / 'scripts'))
from student_mini_gate_power import (gpu_rule, replay, reset_release_cycle, trace_layout,
                                     write_qualifiers)  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--activity', type=Path, required=True)
    ap.add_argument('--ordinal', type=int, required=True)
    ap.add_argument('--program', type=Path, default=R / 'work/optimization/gate_power_fixed/program')
    ap.add_argument('--engine', type=Path, default=R / 'work/optimization/gate_power_fixed/gatesim')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--timeout', type=int, default=7200)
    args = ap.parse_args()
    run_dir = args.activity / 'runs' / f'{args.ordinal:04d}-c0'
    trace = run_dir / 'port-trace.txt'
    args.out.mkdir(parents=True, exist_ok=True)
    begin = reset_release_cycle(trace, 'rst_ni')
    qualify = args.out / 'qualify.txt'
    write_qualifiers(qualify, trace_layout(trace), gpu_rule)
    t0 = time.monotonic()
    sim = replay(args.engine, args.program, trace, args.out, args.timeout, begin_cycle=begin, qualify=qualify,
                 check_from=begin)
    sec = time.monotonic() - t0
    print(json.dumps(dict(ordinal=args.ordinal, trace=str(trace), seconds=sec, begin_cycle=begin,
                          checked_cycles=sim.get('checked_cycles'), mismatched_cycles=sim.get('mismatched_cycles'),
                          races=sim.get('races'), macro_conflicts=sim.get('macro_read_write_conflicts'),
                          windows=len(sim.get('windows', []))), indent=2))


if __name__ == '__main__':
    main()
