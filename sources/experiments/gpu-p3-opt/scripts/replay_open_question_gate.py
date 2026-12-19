#!/usr/bin/env python3
"""Post-route gate-level replay of open-question CPU traces using gatesim_fast3.

Replays the RTL port trace recorded by run_open_question_gpu.py on the
official latency-2 final-view gate program with the same trace adaptation and
qualification rules as the 12-question gate-level Nano replay.  A replay is
exact when every qualified output cycle matches the RTL trace with zero
mismatched cycles and zero races.
"""
from __future__ import annotations
import argparse
import concurrent.futures
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import gpu_rule_lat2, reset_release_cycle, trace_layout, write_qualifiers
from scripts.run_lat2_gate_replays import adapt_trace

BASE = Path('/mnt/e/planA_gate_lat2_full')
ENGINE = BASE / 'gatesim_fast3'
PROGRAM = BASE / 'program'
OQ = R / 'work/optimization/nano_open_questions'


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def parse_tokens(log: Path):
    toks = []
    for line in log.read_text(errors='replace').splitlines():
        if line.startswith('STUDENT_NATIVE_TOKEN '):
            for part in line.split():
                if part.startswith('token='):
                    toks.append(int(part.split('=', 1)[1]))
    return toks


def run_one(name: str, timeout: int):
    qdir = OQ / name
    src = qdir / 'port-trace.txt'
    run_log = qdir / 'run.log'
    out = qdir / 'gate_replay'
    rec_path = out / 'replay_record.json'
    program_ports = json.loads((PROGRAM / 'summary.json').read_text())['ports']
    engine_sha = sha_file(ENGINE)
    rtl_record = json.loads((qdir / 'record.json').read_text())
    rtl_tokens = parse_tokens(run_log)
    if rec_path.is_file():
        try:
            old = json.loads(rec_path.read_text())
            if (old.get('engine_sha256') == engine_sha and old.get('mismatched_cycles') == 0
                    and old.get('races') == 0 and (old.get('checked_cycles') or 0) > 0
                    and (old.get('adapt') or {}).get('original_sha256') == sha_file(src)):
                return old
        except Exception:
            pass
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    adapted, adapt_info = adapt_trace(src, out / 'port-trace.adapted.txt', program_ports)
    begin = reset_release_cycle(adapted, 'rst_ni')
    qual = out / 'qualify.txt'
    write_qualifiers(qual, trace_layout(adapted), gpu_rule_lat2)
    t0 = time.monotonic()
    cmd = [str(ENGINE), str(PROGRAM / 'program.txt'), str(PROGRAM / 'saifmap.txt'),
           str(adapted), str(out), '--begin', str(begin), '--qualify', str(qual),
           '--check-from', str(begin), '--mismatch-log', '200']
    with (out / 'gatesim.log').open('w') as lg:
        proc = subprocess.run(cmd, stdout=lg, stderr=subprocess.STDOUT, timeout=timeout)
    sec = time.monotonic() - t0
    gj = json.loads((out / 'gatesim.json').read_text()) if (out / 'gatesim.json').is_file() else {}
    ok = (proc.returncode == 0 and gj.get('mismatched_cycles') == 0 and gj.get('races') == 0
          and gj.get('checked_cycles', 0) > 0)
    rec = dict(kind='open-question-gate-replay', question=rtl_record.get('question'), name=name,
               source_trace=str(src), source_trace_sha256=sha_file(src),
               adapted_trace=str(adapted), adapt=adapt_info, begin_cycle=begin,
               engine=str(ENGINE), engine_sha256=engine_sha, program=str(PROGRAM),
               seconds=sec, exit_code=proc.returncode,
               cycles=gj.get('cycles'), checked_cycles=gj.get('checked_cycles'),
               mismatched_cycles=gj.get('mismatched_cycles'), races=gj.get('races'),
               macro_read_write_conflicts=gj.get('macro_read_write_conflicts'),
               windows=gj.get('windows'), gatesim=gj,
               rtl_tokens=rtl_tokens,
               rtl_record_tokens=rtl_record.get('tokens'),
               tokens_match_rtl=(rtl_tokens == rtl_record.get('tokens')),
               all_outputs_match_rtl=(gj.get('mismatched_cycles') == 0 and gj.get('races') == 0),
               exact=ok and (rtl_tokens == rtl_record.get('tokens')),
               run_log=str(run_log), run_log_sha256=sha_file(run_log))
    tmp = rec_path.with_suffix('.tmp')
    tmp.write_text(json.dumps(rec, indent=2) + '\n')
    tmp.replace(rec_path)
    if not rec['exact']:
        raise RuntimeError(f'{name}: replay not exact: {rec}')
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--questions', nargs='+', default=['root5', 'tomorrow_weather'])
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--timeout', type=int, default=8 * 3600)
    args = ap.parse_args()
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_one, n, args.timeout): n for n in args.questions}
        for fut in concurrent.futures.as_completed(futs):
            n = futs[fut]
            rec = fut.result()
            results[n] = rec
            print(f"{n} exact={rec['exact']} cycles={rec.get('cycles')} checked={rec.get('checked_cycles')} "
                  f"mismatched={rec.get('mismatched_cycles')} races={rec.get('races')} sec={rec.get('seconds')}",
                  flush=True)
    names = sorted(args.questions)
    summary = dict(
        schema='gpu-open-question-gate-replay-summary-v1',
        questions=names,
        engine=str(ENGINE), engine_sha256=sha_file(ENGINE),
        program=str(PROGRAM),
        all_exact=all(results[n].get('exact') for n in names),
        total_cycles=sum(results[n].get('cycles') or 0 for n in names),
        total_checked_cycles=sum(results[n].get('checked_cycles') or 0 for n in names),
        total_mismatched_cycles=sum(results[n].get('mismatched_cycles') or 0 for n in names),
        total_races=sum(results[n].get('races') or 0 for n in names),
        rows=[dict(name=n, question=results[n].get('question'),
                   exact=results[n].get('exact'), cycles=results[n].get('cycles'),
                   checked_cycles=results[n].get('checked_cycles'),
                   mismatched_cycles=results[n].get('mismatched_cycles'),
                   races=results[n].get('races'), rtl_tokens=results[n].get('rtl_tokens'),
                   tokens_match_rtl=results[n].get('tokens_match_rtl'),
                   source_trace_sha256=results[n].get('source_trace_sha256'),
                   replay_record=str(OQ / n / 'gate_replay' / 'replay_record.json'))
              for n in names],
    )
    out = OQ / 'open_question_gate_summary.json'
    out.write_text(json.dumps(summary, indent=2) + '\n')
    print(out)


if __name__ == '__main__':
    main()
