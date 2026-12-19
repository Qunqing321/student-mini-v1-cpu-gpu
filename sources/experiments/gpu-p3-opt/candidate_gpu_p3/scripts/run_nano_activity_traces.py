import concurrent.futures, json, os, shutil, subprocess, sys, time
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R / 'scripts'))
from run_native_variant import environment

which = sys.argv[1] if len(sys.argv) > 1 else 'cand'
workers = int(sys.argv[2]) if len(sys.argv) > 2 else 2
OUT_ROOT = Path('/mnt/e/planA_nano_traces') / which
OUT_ROOT.mkdir(parents=True, exist_ok=True)

ACT_BASE = R / 'inputs/sources/build/student-mini/gpu-activity-rtl/387fb40799f28509e93a4ac7582cd39e79296e65952533b00c73f4485296339b/vortex-build/sw/runtime'
ACT_CAND = R / 'inputs/sources/build/student-mini/gpu-activity-rtl/03fa0d72cac1761fbe4437086720028be799c6692c552223211bf25a22973965/vortex-build/sw/runtime'
ACT = ACT_CAND if which == 'cand' else ACT_BASE
NANO = json.load(open(R / 'inputs/sources/build/student-mini/nano-gpu-sessions/b88c114e8246a301a2c6911c607fdf24f0c786a068f176b608f6590a71fb1580/completion.json'))['questions']

def baseline_map():
    m = {}
    for d in (R / 'inputs/sources/build/student-mini/native-gpu').iterdir():
        f = d / 'manifest.json'
        if d.is_dir() and f.is_file():
            man = json.loads(f.read_text())
            m[man['image_directory']] = d
    return m

BMAP = baseline_map()

def complete_existing(out: Path):
    tr = out / 'port-trace.txt'
    lg = out / 'run.log'
    if not (tr.exists() and lg.exists()):
        return False
    t = lg.read_text(errors='replace')
    if 'STUDENT_NATIVE_GPU_COMPLETE' not in t or 'STUDENT_NATIVE_GPU status=0' not in t:
        return False
    with tr.open(errors='replace') as f:
        last = None
        for line in f:
            if line.startswith('E '):
                last = line.strip()
    return bool(last)

def run_one(q):
    idx = q['index']
    out = OUT_ROOT / f'q{idx:02d}'
    if complete_existing(out):
        print(json.dumps(dict(index=idx, skipped=True)), flush=True)
        return
    out.mkdir(parents=True, exist_ok=True)
    if which == 'baseline':
        bdir = BMAP[str(Path(q['image']))]
    else:
        bdir = R / 'work/optimization/nano_questions' / f'q{idx:02d}'
    env = environment('rtlsim', bdir)
    libs = env['LD_LIBRARY_PATH'].split(':')
    base_rt = str(R / 'inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f/vortex-build/sw/runtime')
    libs = [str(ACT) if x == base_rt else x for x in libs]
    if str(ACT) not in libs:
        libs.insert(0, str(ACT))
    env['LD_LIBRARY_PATH'] = ':'.join(libs)
    image = Path(q['image']) / 'image.bin'
    cmd = [str(bdir / 'native_nano'), str(image)]
    t0 = time.time()
    log = out / 'run.log'
    with log.open('w') as stream:
        p = subprocess.Popen(cmd, cwd=out, env=env, stdout=stream, stderr=subprocess.STDOUT)
        try:
            rc = p.wait(timeout=3600)
        except subprocess.TimeoutExpired:
            p.kill(); rc = 'timeout'
    dt = round(time.time() - t0, 1)
    text = log.read_text(errors='replace')
    toks = [l.split()[2] for l in text.splitlines() if l.startswith('STUDENT_NATIVE_TOKEN ')]
    perf = [l for l in text.splitlines() if l.startswith('PERF:')]
    complete = 'STUDENT_NATIVE_GPU_COMPLETE' in text
    tr = out / 'port-trace.txt'
    has_end = tr.exists() and any(l.startswith('E ') for l in tr.read_text(errors='replace').splitlines())
    rec = dict(index=idx, which=which, rc=rc, seconds=dt, complete=complete, tokens=toks,
               perf=perf[-1] if perf else None, trace_bytes=tr.stat().st_size if tr.exists() else None,
               trace_has_end=has_end)
    (out / 'record.json').write_text(json.dumps(rec, indent=2) + '\n')
    print(json.dumps(rec), flush=True)

with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
    list(ex.map(run_one, NANO))
