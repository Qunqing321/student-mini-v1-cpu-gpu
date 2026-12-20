#!/usr/bin/env python3
"""Full 12-question gate-level Nano replay using the RTL-scheduling-corrected compact engine.

The compact engine gatesim_fast2 processed macro writes before reads in the same
clock edge; the OpenRAM behavioural models in the Verilator RTL build capture the
read-port value before the write-port update (read-before-write on same-macro
same-address conflicts).  gatesim_fast3 is identical except that read events are
evaluated before write events in process_edge(), matching the RTL schedule.
"""
import argparse, concurrent.futures, hashlib, json, queue, shutil, subprocess, sys, threading, time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import gpu_rule_lat2, reset_release_cycle, trace_layout, write_qualifiers
from scripts.run_lat2_gate_replays import adapt_trace

NANO_TRACES = Path('/mnt/e/planA_nano_traces/cand')
BASE = Path('/mnt/e/planA_gate_lat2_full')
ENGINE = BASE / 'gatesim_fast3'
PROGRAM = BASE / 'program'
NANO_RTL_SUMMARY = R / 'work/optimization/nano_rtl_summary.json'
OUT_NANO = BASE / 'nano_full'
PROGRESS = BASE / 'nano_full_progress.json'
LOG = BASE / 'nano_full.log'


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
    if not log_path.is_file():
        return None
    for line in log_path.read_text(errors='replace').splitlines():
        if line.startswith('STUDENT_NATIVE_TOKEN '):
            for part in line.split():
                if part.startswith('token='):
                    toks.append(int(part.split('=', 1)[1]))
    return toks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--timeout', type=int, default=6 * 3600)
    args = ap.parse_args()
    if not ENGINE.is_file():
        raise SystemExit(f'missing engine {ENGINE}')
    engine_sha = sha_file(ENGINE)
    program_summary = json.loads((PROGRAM / 'summary.json').read_text())
    program_ports = program_summary['ports']
    rtl_by_q = {int(r['index']): r for r in json.loads(NANO_RTL_SUMMARY.read_text())['rows']}
    tasks = []
    for q in range(12):
        src = NANO_TRACES / f'q{q:02d}' / 'port-trace.txt'
        log = NANO_TRACES / f'q{q:02d}' / 'run.log'
        if not src.is_file():
            raise SystemExit(f'missing Nano trace {src}')
        rtl = rtl_by_q.get(q, {})
        tasks.append(dict(kind='nano', question=q, qname=f'q{q:02d}', src=str(src), run_log=str(log),
                          out=str(OUT_NANO / f'q{q:02d}'), end_cycle=end_cycle_of(src),
                          rtl_tokens=rtl.get('tokens'), rtl_cycles=rtl.get('candidate_cycles'),
                          run_log_tokens=parse_rtl_tokens(log)))
    tasks.sort(key=lambda t: -t['end_cycle'])
    OUT_NANO.mkdir(parents=True, exist_ok=True)
    prog_txt = str(PROGRAM / 'program.txt')
    map_txt = str(PROGRAM / 'saifmap.txt')
    lock = threading.Lock()
    t0 = time.time()
    state = dict(start_time=t0, total=len(tasks), completed=0, skipped=0, failed=0,
                 nano_done=[], failures={}, completed_cycles=0, engine_sha256=engine_sha,
                 workers=args.workers, engine=str(ENGINE))

    def write_progress():
        tmp = PROGRESS.with_suffix('.tmp')
        tmp.write_text(json.dumps(state, indent=2) + '\n')
        tmp.replace(PROGRESS)

    def log(msg):
        with lock:
            with LOG.open('a') as f:
                f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}\n')

    def run_task(task):
        src = Path(task['src'])
        out = Path(task['out'])
        rec_path = out / 'replay_record.json'
        if record_valid(rec_path, src, engine_sha):
            with lock:
                state['completed'] += 1; state['skipped'] += 1
                rec = json.loads(rec_path.read_text())
                state['completed_cycles'] += int(rec.get('cycles') or 0)
                state['nano_done'].append(task['qname'])
                write_progress()
            return
        try:
            if out.exists():
                shutil.rmtree(out)
            out.mkdir(parents=True)
            t1 = time.monotonic()
            adapted, adapt_info = adapt_trace(src, out / 'port-trace.adapted.txt', program_ports)
            begin = reset_release_cycle(adapted, 'rst_ni')
            qual = out / 'qualify.txt'
            write_qualifiers(qual, trace_layout(adapted), gpu_rule_lat2)
            cmd = [str(ENGINE), prog_txt, map_txt, str(adapted), str(out),
                   '--begin', str(begin), '--qualify', str(qual), '--check-from', str(begin),
                   '--mismatch-log', '200']
            with (out / 'gatesim.log').open('w') as lg:
                proc = subprocess.run(cmd, stdout=lg, stderr=subprocess.STDOUT, timeout=args.timeout)
            sec = time.monotonic() - t1
            gj = json.loads((out / 'gatesim.json').read_text()) if (out / 'gatesim.json').is_file() else {}
            ok = (proc.returncode == 0 and gj.get('mismatched_cycles') == 0 and gj.get('races') == 0
                  and gj.get('checked_cycles', 0) > 0)
            if not ok:
                raise RuntimeError(f'exit={proc.returncode} mismatched={gj.get("mismatched_cycles")} races={gj.get("races")} checked={gj.get("checked_cycles")}')
            rec = dict(question=task['question'], qname=task['qname'],
                       trace=str(adapted), source_trace=str(src), adapt=adapt_info,
                       engine='gatesim_fast3_read_before_write_fix',
                       engine_path=str(ENGINE), engine_sha256=engine_sha,
                       engine_variant='compact unary-collapse + clock-tree alias + bit-packed value replay engine; process_edge reads macro memory before same-edge macro writes (matches Verilator OpenRAM behavioral-model scheduling)',
                       program=str(PROGRAM),
                       original_program_counts=dict(nets=program_summary['nets'], elements=program_summary['elements'],
                                                    flops=program_summary['flops'], macros=program_summary['macros']),
                       compact_replay_counts=dict(nets=gj.get('nets'), elements=gj.get('elements'),
                                                  flops=gj.get('flops'), macros=gj.get('macros')),
                       seconds=sec, begin_cycle=begin,
                       cycles=gj.get('cycles'), checked_cycles=gj.get('checked_cycles'),
                       mismatched_cycles=gj.get('mismatched_cycles'), races=gj.get('races'),
                       macro_read_write_conflicts=gj.get('macro_read_write_conflicts'),
                       windows=gj.get('windows'), gatesim_json=gj,
                       rtl_tokens=task.get('rtl_tokens'), rtl_cycles=task.get('rtl_cycles'),
                       run_log_tokens=task.get('run_log_tokens'),
                       original_run_log=task.get('run_log'))
            tmp = rec_path.with_suffix('.tmp')
            tmp.write_text(json.dumps(rec, indent=2) + '\n')
            tmp.replace(rec_path)
            with lock:
                state['completed'] += 1
                state['completed_cycles'] += int(rec.get('cycles') or 0)
                state['nano_done'].append(task['qname'])
                write_progress()
            log(f'DONE nano {task["qname"]} cycles={rec["cycles"]} checked={rec["checked_cycles"]} sec={sec:.1f}')
        except Exception as e:
            with lock:
                state['completed'] += 1
                state['failed'] += 1
                state['failures'][f'nano:{task["qname"]}:'] = str(e)
                write_progress()
            log(f'FAIL nano {task["qname"]}: {e}')

    write_progress()
    log(f'START nano tasks={len(tasks)} workers={args.workers} engine_sha={engine_sha}')
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(run_task, tasks))
    state['elapsed_seconds'] = time.time() - state['start_time']
    state['finished'] = True
    write_progress()
    log(f'FINISH nano completed={state["completed"]} skipped={state["skipped"]} failed={state["failed"]} elapsed={state["elapsed_seconds"]:.1f}s')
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
                   engine=str(ENGINE), engine_sha256=engine_sha,
                   program=str(PROGRAM),
                   expected_questions=12, exact_questions=len(exact),
                   total_cycles=sum(r['cycles'] or 0 for r in exact),
                   total_checked_cycles=sum(r['checked_cycles'] or 0 for r in exact),
                   total_mismatched_cycles=sum(r['mismatched_cycles'] or 0 for r in exact),
                   total_races=sum(r['races'] or 0 for r in exact),
                   all_exact=(len(exact) == 12 and all(r['mismatched_cycles'] == 0 and r['races'] == 0 for r in exact)),
                   cross_validation_with_reference_engine=str(BASE / 'validate_fast3_summary.json'),
                   questions=rows)
    (OUT_NANO / 'summary_nano_full.json').write_text(json.dumps(summary, indent=2) + '\n')
    if state['failed']:
        sys.exit(1)


if __name__ == '__main__':
    main()
