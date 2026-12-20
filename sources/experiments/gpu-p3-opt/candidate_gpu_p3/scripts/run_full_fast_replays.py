#!/usr/bin/env python3
"""Resumable full official latency-2 gate-level replay driver (1000 base + 1000 cand + 12 Nano).

Uses the validated compact gate-replay engine (gatesim_fast2) which collapses
unary identity/inverter gates and the pure clock tree and is exact against the
reference gatesim engine on all 33 canonical official latency-2 sample replays.
All outputs and per-trace replay_record.json files are resumable: completed
records with matching source-trace SHA-256 are skipped on restart.
"""
import argparse, concurrent.futures, hashlib, json, os, queue, shutil, subprocess, sys, threading, time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import gpu_rule_lat2, reset_release_cycle, trace_layout, write_qualifiers
from scripts.run_lat2_gate_replays import adapt_trace

LAT2_TRACES = R / 'work/planA_flat/activity_lat2_traces'
NANO_TRACES = Path('/mnt/e/planA_nano_traces/cand')
BASE = Path('/mnt/e/planA_gate_lat2_full')
ENGINE_LAT2 = BASE / 'gatesim_fast2'
ENGINE_NANO = BASE / 'gatesim_fast3'
PROGRAM = BASE / 'program'
NANO_RTL_SUMMARY = R / 'work/optimization/nano_rtl_summary.json'
OUT_LAT2 = BASE / 'replays_full'
OUT_NANO = BASE / 'nano_full'


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def end_cycle_of(path: Path) -> int:
    size = path.stat().st_size
    with path.open('rb') as f:
        f.seek(max(0, size - 512))
        tail = f.read().decode(errors='ignore').splitlines()
    for line in reversed(tail):
        if line.startswith('E '):
            return int(line.split()[1])
    return 0


def record_valid(rec_path: Path, src: Path, engine_sha: str) -> bool:
    if not rec_path.is_file():
        return False
    try:
        rec = json.loads(rec_path.read_text())
    except Exception:
        return False
    if rec.get('engine_sha256') != engine_sha:
        return False
    if rec.get('mismatched_cycles') != 0 or rec.get('races') != 0:
        return False
    if not (isinstance(rec.get('checked_cycles'), int) and rec['checked_cycles'] > 0):
        return False
    adapt = rec.get('adapt') or {}
    if adapt.get('original_sha256') != sha_file(src):
        return False
    return True


def parse_rtl_tokens(log_path: Path):
    toks = []
    for line in log_path.read_text(errors='replace').splitlines():
        if line.startswith('STUDENT_NATIVE_TOKEN '):
            for part in line.split():
                if part.startswith('token='):
                    toks.append(int(part.split('=', 1)[1]))
    return toks


def make_tasks(args):
    tasks = []
    if not args.skip_lat2:
        whiches = ['base', 'cand'] if args.which == 'all' else [args.which]
        for w in whiches:
            for o in range(1000):
                src = LAT2_TRACES / w / 'runs' / f'{o:04d}-c0' / 'port-trace.txt'
                if not src.is_file():
                    raise SystemExit(f'missing trace {src}')
                tasks.append(dict(kind='lat2', which=w, ordinal=o, src=str(src), out=str(OUT_LAT2 / f'{w}-{o:04d}'),
                                  end_cycle=end_cycle_of(src)))
        if args.smoke:
            tasks = [t for t in tasks if (t['which'], t['ordinal']) in {('base', 0), ('cand', 0)}]
    if (not args.skip_nano) and not args.smoke:
        rtl_rows = json.loads(NANO_RTL_SUMMARY.read_text())['rows']
        rtl_by_q = {int(r['index']): r for r in rtl_rows}
        for q in range(12):
            src = NANO_TRACES / f'q{q:02d}' / 'port-trace.txt'
            log = NANO_TRACES / f'q{q:02d}' / 'run.log'
            if not src.is_file():
                raise SystemExit(f'missing Nano trace {src}')
            rtl = rtl_by_q.get(q, {})
            tasks.append(dict(kind='nano', question=q, qname=f'q{q:02d}', src=str(src), run_log=str(log),
                              out=str(OUT_NANO / f'q{q:02d}'), end_cycle=end_cycle_of(src),
                              rtl_tokens=rtl.get('tokens'), rtl_cycles=rtl.get('candidate_cycles'),
                              run_log_tokens=parse_rtl_tokens(log) if log.is_file() else None))
    if args.limit_lat2 and not args.skip_lat2:
        lat = [t for t in tasks if t['kind'] == 'lat2']
        other = [t for t in tasks if t['kind'] != 'lat2']
        lat.sort(key=lambda t: -t['end_cycle'])
        tasks = lat[:args.limit_lat2] + other
    tasks.sort(key=lambda t: -t['end_cycle'])
    return tasks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--skip-lat2', action='store_true')
    ap.add_argument('--skip-nano', action='store_true')
    ap.add_argument('--which', choices=['all', 'base', 'cand'], default='all')
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--limit-lat2', type=int, default=0)
    ap.add_argument('--timeout', type=int, default=6 * 3600)
    args = ap.parse_args()
    if (not args.skip_lat2) and not ENGINE_LAT2.is_file():
        raise SystemExit(f'missing engine {ENGINE_LAT2}')
    if (not args.skip_nano) and not args.smoke and not ENGINE_NANO.is_file():
        raise SystemExit(f'missing engine {ENGINE_NANO}')
    engine_sha = sha_file(ENGINE_LAT2)
    engine_sha_nano = sha_file(ENGINE_NANO) if ENGINE_NANO.is_file() else None
    program_ports = json.loads((PROGRAM / 'summary.json').read_text())['ports']
    program_summary = json.loads((PROGRAM / 'summary.json').read_text())
    tasks = make_tasks(args)
    OUT_LAT2.mkdir(parents=True, exist_ok=True)
    OUT_NANO.mkdir(parents=True, exist_ok=True)
    prog_txt = str(PROGRAM / 'program.txt')
    map_txt = str(PROGRAM / 'saifmap.txt')
    log_path = BASE / 'full_replay.log'
    log_lock = threading.Lock()
    progress_path = BASE / 'full_replay_progress.json'
    done_lock = threading.Lock()
    state = dict(start_time=time.time(), total=len(tasks), completed=0, skipped=0, failed=0,
                 lat2_base=0, lat2_cand=0, nano_done=[], failures={}, completed_cycles=0,
                 engine_sha256=engine_sha, nano_engine_sha256=engine_sha_nano, workers=args.workers)
    cpu_q = queue.Queue()
    for c in range(args.workers):
        cpu_q.put(c)
    tq = queue.Queue()
    for t in tasks:
        tq.put(t)

    def write_progress():
        tmp = progress_path.with_suffix('.tmp')
        tmp.write_text(json.dumps(state, indent=2) + '\n')
        tmp.replace(progress_path)

    def log(msg):
        with log_lock:
            with log_path.open('a') as f:
                f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}\n')

    # Pre-populate skip count before running? Do it in workers and track.
    def run_task(task):
        kind = task['kind']
        src = Path(task['src'])
        out = Path(task['out'])
        if kind == 'lat2':
            meta = dict(which=task['which'], ordinal=task['ordinal'])
        else:
            meta = dict(question=task['question'], qname=task['qname'])
        rec_path = out / 'replay_record.json'
        task_engine = ENGINE_LAT2 if kind == 'lat2' else ENGINE_NANO
        task_engine_sha = engine_sha if kind == 'lat2' else engine_sha_nano
        if record_valid(rec_path, src, task_engine_sha):
            with done_lock:
                state['completed'] += 1; state['skipped'] += 1
                rec = json.loads(rec_path.read_text())
                state['completed_cycles'] += int(rec.get('cycles') or 0)
                if kind == 'lat2':
                    state['lat2_' + task['which']] += 1
                else:
                    state['nano_done'].append(task['qname'])
            return
        cpu = cpu_q.get()
        try:
            if out.exists():
                shutil.rmtree(out)
            out.mkdir(parents=True)
            t0 = time.monotonic()
            adapted, adapt_info = adapt_trace(src, out / 'port-trace.adapted.txt', program_ports)
            begin = reset_release_cycle(adapted, 'rst_ni')
            qual = out / 'qualify.txt'
            write_qualifiers(qual, trace_layout(adapted), gpu_rule_lat2)
            cmd = ['taskset', '-c', str(cpu), str(task_engine), prog_txt, map_txt, str(adapted), str(out),
                   '--begin', str(begin), '--qualify', str(qual), '--check-from', str(begin),
                   '--mismatch-log', '200']
            with (out / 'gatesim.log').open('w') as lg:
                proc = subprocess.run(cmd, stdout=lg, stderr=subprocess.STDOUT, timeout=args.timeout)
            sec = time.monotonic() - t0
            gj = json.loads((out / 'gatesim.json').read_text()) if (out / 'gatesim.json').is_file() else {}
            ok = (proc.returncode == 0 and gj.get('mismatched_cycles') == 0 and gj.get('races') == 0
                  and gj.get('checked_cycles', 0) > 0)
            if not ok:
                raise RuntimeError(f'exit={proc.returncode} mismatched={gj.get("mismatched_cycles")} races={gj.get("races")} checked={gj.get("checked_cycles")}')
            rec = dict(meta)
            rec.update(dict(
                trace=str(adapted), source_trace=str(src), adapt=adapt_info,
                engine=('gatesim_fast2' if kind == 'lat2' else 'gatesim_fast3_read_before_write_fix'),
                engine_path=str(task_engine), engine_sha256=task_engine_sha,
                engine_variant=('compact unary-collapse + clock-tree alias + bit-packed value replay engine derived from official gatesim engine'
                                if kind == 'lat2' else
                                'compact engine with process_edge macro read-before-write scheduling matching the Verilator OpenRAM behavioral model'),
                program=str(PROGRAM),
                original_program_counts=dict(nets=program_summary['nets'], elements=program_summary['elements'],
                                             flops=program_summary['flops'], macros=program_summary['macros']),
                compact_replay_counts=dict(nets=gj.get('nets'), elements=gj.get('elements'),
                                           flops=gj.get('flops'), macros=gj.get('macros')),
                seconds=sec, begin_cycle=begin,
                cycles=gj.get('cycles'), checked_cycles=gj.get('checked_cycles'),
                mismatched_cycles=gj.get('mismatched_cycles'), races=gj.get('races'),
                macro_read_write_conflicts=gj.get('macro_read_write_conflicts'),
                windows=gj.get('windows'), gatesim_json=gj))
            if kind == 'nano':
                rec.update(dict(rtl_tokens=task.get('rtl_tokens'), rtl_cycles=task.get('rtl_cycles'),
                                run_log_tokens=task.get('run_log_tokens'),
                                original_run_log=task.get('run_log')))
            tmp = rec_path.with_suffix('.tmp')
            tmp.write_text(json.dumps(rec, indent=2) + '\n')
            tmp.replace(rec_path)
            with done_lock:
                state['completed'] += 1
                state['completed_cycles'] += int(rec.get('cycles') or 0)
                if kind == 'lat2':
                    state['lat2_' + task['which']] += 1
                else:
                    state['nano_done'].append(task['qname'])
                write_progress()
            log(f'DONE {kind} {task.get("which", "")} {task.get("ordinal", task.get("qname", ""))} cycles={rec["cycles"]} checked={rec["checked_cycles"]} sec={sec:.1f}')
        except Exception as e:
            with done_lock:
                state['completed'] += 1
                state['failed'] += 1
                key = f'{kind}:{task.get("which", task.get("qname", ""))}:{task.get("ordinal", "")}'
                state['failures'][key] = str(e)
                write_progress()
            log(f'FAIL {kind} {task.get("which", "")} {task.get("ordinal", task.get("qname", ""))}: {e}')
        finally:
            cpu_q.put(cpu)

    write_progress()
    log(f'START tasks={len(tasks)} workers={args.workers} lat2_engine_sha={engine_sha} nano_engine_sha={engine_sha_nano}')
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        # submit in longest-first order so long Nano/long traces start early
        list(ex.map(run_task, tasks))
    state['elapsed_seconds'] = time.time() - state['start_time']
    state['finished'] = True
    write_progress()
    log(f'FINISH completed={state["completed"]} skipped={state["skipped"]} failed={state["failed"]} elapsed={state["elapsed_seconds"]:.1f}s')
    # Build consolidated summaries from all valid records.
    def build_lat2_summary():
        rows = []
        for w in ('base', 'cand'):
            for o in range(1000):
                rp = OUT_LAT2 / f'{w}-{o:04d}' / 'replay_record.json'
                if not rp.is_file():
                    rows.append(dict(which=w, ordinal=o, status='missing'))
                    continue
                r = json.loads(rp.read_text())
                rows.append(dict(which=w, ordinal=o, status='exact' if (r.get('mismatched_cycles') == 0 and r.get('races') == 0 and r.get('checked_cycles', 0) > 0) else 'error',
                                 cycles=r.get('cycles'), checked_cycles=r.get('checked_cycles'),
                                 mismatched_cycles=r.get('mismatched_cycles'), races=r.get('races'),
                                 macro_read_write_conflicts=r.get('macro_read_write_conflicts'),
                                 seconds=r.get('seconds'), source_trace=r.get('source_trace'),
                                 original_sha256=(r.get('adapt') or {}).get('original_sha256'),
                                 adapted_sha256=(r.get('adapt') or {}).get('adapted_sha256'),
                                 engine=r.get('engine'), engine_sha256=r.get('engine_sha256'),
                                 trace_end_cycle=r.get('cycles')))
        # only produce lat2 summary if this invocation covered all or files exist; always build snapshot
        exact = [r for r in rows if r['status'] == 'exact']
        summary = dict(schema='gpu-latency2-gate-replay-full-summary-v1',
                       engine=str(ENGINE_LAT2), engine_sha256=engine_sha,
                       program=str(PROGRAM),
                       original_program_counts=dict(nets=program_summary['nets'], elements=program_summary['elements'],
                                                    flops=program_summary['flops'], macros=program_summary['macros']),
                       expected_traces=2000, exact_traces=len(exact),
                       base_exact=sum(1 for r in exact if r['which'] == 'base'),
                       cand_exact=sum(1 for r in exact if r['which'] == 'cand'),
                       total_cycles=sum(r['cycles'] or 0 for r in exact),
                       total_checked_cycles=sum(r['checked_cycles'] or 0 for r in exact),
                       total_mismatched_cycles=sum(r['mismatched_cycles'] or 0 for r in exact),
                       total_races=sum(r['races'] or 0 for r in exact),
                       all_exact=(len(exact) == 2000 and all(r['mismatched_cycles'] == 0 and r['races'] == 0 for r in exact)),
                       cross_validation_with_reference_engine=str(BASE / 'validate_fast2_summary.json'),
                       traces=rows)
        outp = OUT_LAT2 / 'summary_lat2_full.json'
        if any(r['status'] != 'missing' for r in rows):
            outp.write_text(json.dumps(summary, indent=2) + '\n')
        return summary

    def build_nano_summary():
        rows = []
        for q in range(12):
            rp = OUT_NANO / f'q{q:02d}' / 'replay_record.json'
            if not rp.is_file():
                rows.append(dict(question=q, qname=f'q{q:02d}', status='missing')); continue
            r = json.loads(rp.read_text())
            rows.append(dict(question=q, qname=f'q{q:02d}',
                             status='exact' if (r.get('mismatched_cycles') == 0 and r.get('races') == 0 and r.get('checked_cycles', 0) > 0) else 'error',
                             cycles=r.get('cycles'), checked_cycles=r.get('checked_cycles'),
                             mismatched_cycles=r.get('mismatched_cycles'), races=r.get('races'),
                             seconds=r.get('seconds'), source_trace=r.get('source_trace'),
                             original_sha256=(r.get('adapt') or {}).get('original_sha256'),
                             adapted_sha256=(r.get('adapt') or {}).get('adapted_sha256'),
                             rtl_tokens=r.get('rtl_tokens'), run_log_tokens=r.get('run_log_tokens'),
                             rtl_cycles=r.get('rtl_cycles'), engine=r.get('engine'), engine_sha256=r.get('engine_sha256')))
        exact = [r for r in rows if r['status'] == 'exact']
        summary = dict(schema='gpu-nano-gate-replay-full-summary-v1',
                       engine=str(ENGINE_NANO), engine_sha256=engine_sha_nano,
                       program=str(PROGRAM),
                       expected_questions=12, exact_questions=len(exact),
                       total_cycles=sum(r['cycles'] or 0 for r in exact),
                       total_checked_cycles=sum(r['checked_cycles'] or 0 for r in exact),
                       total_mismatched_cycles=sum(r['mismatched_cycles'] or 0 for r in exact),
                       total_races=sum(r['races'] or 0 for r in exact),
                       all_exact=(len(exact) == 12 and all(r['mismatched_cycles'] == 0 and r['races'] == 0 for r in exact)),
                       cross_validation_with_reference_engine=str(BASE / 'validate_fast3_summary.json'),
                       questions=rows)
        outp = OUT_NANO / 'summary_nano_full.json'
        if any(r['status'] != 'missing' for r in rows):
            outp.write_text(json.dumps(summary, indent=2) + '\n')
        return summary

    if not args.skip_lat2:
        s = build_lat2_summary(); log(f'SUMMARY lat2 exact={s["exact_traces"]}/{s["expected_traces"]} all_exact={s["all_exact"]}')
    if (not args.skip_nano) and not args.smoke:
        s = build_nano_summary(); log(f'SUMMARY nano exact={s["exact_questions"]}/{s["expected_questions"]} all_exact={s["all_exact"]}')
    if state['failed']:
        sys.exit(1)


if __name__ == '__main__':
    main()
