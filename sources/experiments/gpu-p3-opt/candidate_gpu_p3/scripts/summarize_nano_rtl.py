#!/usr/bin/env python3
"""Parse instrumented q00 Nano RTL logs into token-exactness and timing breakdown."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def parse_log(path: Path):
    lines = path.read_text(errors='replace').splitlines()
    token_lines = [l for l in lines if l.startswith('STUDENT_NATIVE_TOKEN ')]
    complete_lines = [l for l in lines if l.startswith('STUDENT_NATIVE_GPU_COMPLETE ')]
    timing = [l for l in lines if l.startswith('STUDENT_NATIVE_TIMING ')]
    perf = [l for l in lines if l.startswith('PERF:')]
    tokens = []
    for l in token_lines:
        m = re.search(r' step=(\d+) token=(\d+) ', l)
        if m:
            tokens.append([int(m.group(1)), int(m.group(2))])
    rec = dict(
        token_lines=len(token_lines),
        token_line_sha256=hashlib.sha256(('\n'.join(token_lines)).encode()).hexdigest() if token_lines else None,
        tokens=tokens,
        complete_line=complete_lines[-1] if len(complete_lines) == 1 else None,
        complete_ok=len(complete_lines) == 1,
        timing_line=timing[-1] if timing else None,
    )
    if perf:
        m = re.match(r'^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$', perf[-1])
        if m:
            rec.update(instructions=int(m.group(1)), cycles=int(m.group(2)), ipc=float(m.group(3)))
    if timing:
        m = re.match(r'^STUDENT_NATIVE_TIMING start=(\d+) end=(\d+) steps=(.*)$', timing[-1])
        if m:
            start, end = int(m.group(1)), int(m.group(2))
            steps = [int(x) for x in m.group(3).split(',') if x]
            rec.update(kernel_start_cycle=start, kernel_end_cycle=end,
                       kernel_cycles=end - start, step_cycles=steps,
                       first_token_latency_cycles=(steps[0] - start) if steps else None,
                       inter_token_cycles=[steps[i] - steps[i - 1] for i in range(1, len(steps))],
                       mean_inter_token_cycles=(sum(steps[i] - steps[i - 1] for i in range(1, len(steps))) /
                                                (len(steps) - 1)) if len(steps) > 1 else None,
                       last_step_to_end=(end - steps[-1]) if steps else None)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baseline', type=Path, required=True)
    ap.add_argument('--candidate', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    b = parse_log(args.baseline)
    c = parse_log(args.candidate)
    same_tokens = b['tokens'] == c['tokens']
    same_state = b['token_line_sha256'] == c['token_line_sha256'] and b['token_line_sha256'] is not None
    same_complete = b['complete_line'] == c['complete_line'] and b['complete_line'] is not None
    def ratio(x, y):
        return x / y if x and y else None
    out = dict(
        baseline_log=str(args.baseline), candidate_log=str(args.candidate),
        exact_tokens=same_tokens, exact_token_state=same_state, exact_complete=same_complete,
        baseline=b, candidate=c,
        ratios=dict(
            full_session_cycles=ratio(b.get('cycles'), c.get('cycles')),
            kernel_cycles=ratio(b.get('kernel_cycles'), c.get('kernel_cycles')),
            first_token_latency=ratio(b.get('first_token_latency_cycles'), c.get('first_token_latency_cycles')),
            mean_inter_token=ratio(b.get('mean_inter_token_cycles'), c.get('mean_inter_token_cycles')),
            instructions=ratio(b.get('instructions'), c.get('instructions')),
        ),
        gains_percent={k: None if v is None else (v - 1) * 100 for k, v in dict(
            full_session_cycles=ratio(b.get('cycles'), c.get('cycles')),
            kernel_cycles=ratio(b.get('kernel_cycles'), c.get('kernel_cycles')),
            first_token_latency=ratio(b.get('first_token_latency_cycles'), c.get('first_token_latency_cycles')),
            mean_inter_token=ratio(b.get('mean_inter_token_cycles'), c.get('mean_inter_token_cycles')),
            instructions=ratio(b.get('instructions'), c.get('instructions')),
        ).items()},
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
