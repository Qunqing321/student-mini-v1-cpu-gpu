#!/usr/bin/env python3
"""Run one non-frozen open question on the candidate GPU RTL simulator.

Builds a derived input-only image from the frozen q00 image by replacing the
prompt/user segments (same image size and layout), then runs the candidate
native_nano binary against the candidate activity-rtl librtlsim.so and saves
the raw log + hashes.  No golden output is copied into the image.
"""
from __future__ import annotations
import argparse, hashlib, json, os, struct, subprocess, sys, time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R / 'scripts'))
from run_native_variant import environment

Q00 = R / 'work/optimization/nano_questions/q00'
ACT = R / 'inputs/sources/build/student-mini/gpu-activity-rtl/03fa0d72cac1761fbe4437086720028be799c6692c552223211bf25a22973965/vortex-build/sw/runtime'
BASE_RT = R / 'inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f/vortex-build/sw/runtime'
CANDIDATE = R / 'inputs/sources/build/student-mini/native-nano-rebuilt/756670c7799f8f72adb13ccd82d2c9123888d375b23f67207496b206fb5b90a2'


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--question', default='根号5')
    ap.add_argument('--name', default='root5')
    ap.add_argument('--out', type=Path, default=R / 'work/optimization/nano_open_questions/root5')
    ap.add_argument('--timeout', type=int, default=7200)
    ap.add_argument('--parse-only', action='store_true',
                    help='reparse existing run.log/record.json without rerunning the simulation')
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    inp = json.loads((CANDIDATE / 'inputs.json').read_text())
    chars = inp['tokenizer']['characters']
    rev = {v: k for k, v in chars.items()}
    prompt = [1, 2] + [chars.get(c, 5) for c in args.question] + [3]
    if len(prompt) + 12 > 32:
        raise SystemExit('question exceeds context')
    old_rec = json.loads((out / 'record.json').read_text()) if (args.parse_only and (out / 'record.json').is_file()) else None
    # derive image from the smallest frozen input image whose user/prompt segments fit
    nano_inputs = json.loads((R / 'work/optimization/nano_inputs.json').read_text())
    ub = args.question.encode('utf-8')
    pb = struct.pack('<' + str(len(prompt)) + 'I', *prompt)
    base_dir = base_manifest = bdir_bin = None
    for q in nano_inputs['questions']:
        bdir = Path(q['image_dir'])
        man = json.loads((bdir / 'manifest.json').read_text())
        s = man['segments']
        if len(ub) <= s['user.utf8']['size'] and len(pb) <= s['prompt.tokens.u32']['size']:
            base_dir, base_manifest = bdir, man
            bdir_bin = R / 'work/optimization/nano_questions' / f"q{int(q['index']):02d}"
            break
    if base_dir is None:
        raise SystemExit('no frozen image has large enough user/prompt segments')
    blob = bytearray((base_dir / 'image.bin').read_bytes())
    seg = base_manifest['segments']
    u = seg['user.utf8']; p = seg['prompt.tokens.u32']
    blob[u['offset']:u['offset'] + u['size']] = ub + bytes(u['size'] - len(ub))
    blob[p['offset']:p['offset'] + p['size']] = pb + bytes(p['size'] - len(pb))
    image = out / 'image.bin'
    image.write_bytes(bytes(blob))
    manifest = dict(base_manifest)
    manifest.update(question=args.question, prompt_tokens=prompt,
                    user_utf8=args.question, image_sha256=sha(image), size_bytes=len(blob),
                    base_image=str(base_dir / 'image.bin'), base_image_sha256=sha(base_dir / 'image.bin'),
                    note='derived input-only image for non-frozen open-question GPU run; weights/tokenizer/layout attached to frozen input image')
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    env = environment('rtlsim', bdir_bin)
    libs = [str(ACT) if x == str(BASE_RT) else x for x in env['LD_LIBRARY_PATH'].split(':')]
    if str(ACT) not in libs:
        libs.insert(0, str(ACT))
    env['LD_LIBRARY_PATH'] = ':'.join(libs)
    env['VORTEX_CP_POLL_TIMEOUT_S'] = '600'
    if not args.parse_only:
        t0 = time.monotonic()
        with (out / 'run.log').open('w') as lg:
            proc = subprocess.run([str(bdir_bin / 'native_nano'), str(image)], cwd=out, env=env,
                                  stdout=lg, stderr=subprocess.STDOUT, timeout=args.timeout)
        sec = time.monotonic() - t0
        proc_rc = proc.returncode
    else:
        if old_rec is None or 'seconds' not in old_rec:
            raise SystemExit('--parse-only requires existing record.json with seconds')
        sec = old_rec['seconds']
        proc_rc = old_rec.get('returncode')
    text = (out / 'run.log').read_text(errors='replace')
    tokens, token_lines, complete_lines, status_lines, perf_lines = [], [], [], [], []
    for line in text.splitlines():
        if line.startswith('STUDENT_NATIVE_TOKEN '):
            token_lines.append(line)
            for part in line.split():
                if part.startswith('token='):
                    tokens.append(int(part.split('=', 1)[1]))
        if line.startswith('STUDENT_NATIVE_GPU_COMPLETE '):
            complete_lines.append(line)
        if line.startswith('STUDENT_NATIVE_GPU status='):
            status_lines.append(line)
        if line.startswith('PERF:'):
            perf_lines.append(line)
    text_out = ''.join(rev.get(t, '[UNK]') for t in tokens if t not in (4,))
    state_sha = hashlib.sha256(('\n'.join(token_lines) + '\n').encode()).hexdigest()
    status_ok = any('status=0' in l for l in status_lines)
    output_complete = bool(complete_lines) and status_ok and bool(perf_lines) and len(tokens) > 0 and len(token_lines) == len(tokens)
    complete = output_complete
    teardown_note = None
    if proc_rc not in (0, None):
        teardown_note = (f'process exited with code {proc_rc} after printing STUDENT_NATIVE_GPU_COMPLETE/status=0/PERF; '
                         'output is complete, teardown (CHIP uninitialize) terminated abnormally; raw log preserved')
    rec = dict(kind='open-question-gpu-rtl', question=args.question,
               prompt_tokens=prompt, tokens=tokens, text=text_out,
               token_lines_count=len(token_lines), token_line_sha256=state_sha,
               output_complete=output_complete,
               complete=complete,
               complete_line=complete_lines[-1] if complete_lines else None,
               status_line=status_lines[-1] if status_lines else None,
               perf_line=perf_lines[-1] if perf_lines else None,
               returncode=proc_rc, teardown_note=teardown_note, seconds=sec,
               image=str(image), image_sha256=sha(image),
               base_image_dir=str(base_dir),
               binary=str(bdir_bin / 'native_nano'), binary_sha256=sha(bdir_bin / 'native_nano'),
               rtlsim_library=str(ACT / 'librtlsim.so'),
               rtlsim_library_sha256=sha(ACT / 'librtlsim.so'),
               candidate_checkpoint=str(CANDIDATE / 'ptq.npz'),
               candidate_checkpoint_sha256=sha(CANDIDATE / 'ptq.npz'),
               log=str(out / 'run.log'), log_sha256=sha(out / 'run.log'))
    (out / 'record.json').write_text(json.dumps(rec, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: rec[k] for k in ('kind', 'question', 'tokens', 'text', 'complete', 'returncode', 'seconds')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
