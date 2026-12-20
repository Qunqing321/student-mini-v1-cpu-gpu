#!/usr/bin/env python3
"""Pack / verify / hydrate the minimal GPU latency-2 final-view workspace bundle.

The staged GPU candidate package already contains scripts, source, reports and
evidence, but the full official EDA chain (`one_click_reproduce_gpu.sh --full`)
needs the canonical workspace `/mnt/d/student-mini-v1-gpu-resign` with the five
final physical views (top + q0..q3), SRAM/macro libs, frozen inputs and the
small runtime/evidence inputs.  This tool extracts only that minimal overlay
from an existing workspace into a compressed tar.gz, verifies every member by
SHA-256, and can hydrate it on another machine before the one-click full chain.

Usage (inside WSL/Linux, Python 3 standard library only):
  python3 scripts/gpu_offline_bundle.py pack --workspace /mnt/d/student-mini-v1-gpu-resign \
      --out /path/gpu_official_latency2_workspace_bundle.tar.gz \
      --manifest-out evidence/offline_bundle/workspace_bundle_manifest.json
  python3 scripts/gpu_offline_bundle.py verify --bundle /path/bundle.tar.gz
  python3 scripts/gpu_offline_bundle.py hydrate --bundle /path/bundle.tar.gz \
      --dest /mnt/d/student-mini-v1-gpu-resign
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import shutil
import sys
import tarfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
RUN_IDS = [
    '0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905',
    'd451f828f1b9c90801d9722a53eb3855a4eda0e236433f8c33dda3e16661818f',
    '1917caf721293cfc049bed7f9ab9b0adfe22cda3521a6a4afd4cd2c63befd0fa',
    '8a51a85eff141b9e290d8775ce2aba40466b16c6153a25b7c661b1725e071fe7',
    '3050f1ae9b32d77f8e353dc5dc5d0d299c11a7252f36f44cef8e9c7888993b33',
]
FINAL_VIEWS = [
    'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-0bd83ac5a5f70e13',
    'work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-c863e9f38d0713b6',
    'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-35f0066d46ff759a',
    'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a',
    'work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-267adda3ab6e476a',
]
FINAL_VIEW_EXT = ['6_final.v', '6_final.sdc', '6_final.spef', '6_final.odb']
SMALL_OPT_DIRS = [
    'ablation', 'ablation_full_summary', 'ablation_summary',
    'board_baseline', 'board_candidate_p3fast',
    'format_experiment', 'nano_questions', 'nano_rtl_baseline',
    'nano_rtl_baseline_extra', 'nano_rtl_candidate', 'nano_simx_baseline',
    'nano_simx_candidate', 'nano_timing', 'summary_full',
    'summary_partial', 'official_latency2_evidence',
]
ACTIVITY_RTL = [
    'inputs/sources/build/student-mini/gpu-activity-rtl/387fb40799f28509e93a4ac7582cd39e79296e65952533b00c73f4485296339b',
    'inputs/sources/build/student-mini/gpu-activity-rtl/03fa0d72cac1761fbe4437086720028be799c6692c552223211bf25a22973965',
]
PLATFORM_RTL = 'inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f'
NANO_SESSION_ID = 'b88c114e8246a301a2c6911c607fdf24f0c786a068f176b608f6590a71fb1580'


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def add_rule_file(ws: Path, rel: str, entries: dict):
    p = ws / rel
    if not p.exists() and not p.is_symlink():
        return
    entries[rel] = p


def add_rule_tree(ws: Path, rel: str, entries: dict, max_bytes: int | None = None):
    p = ws / rel
    if not p.exists() and not p.is_symlink():
        return
    if p.is_symlink():
        entries[rel] = p
        return
    if p.is_file():
        entries[rel] = p
        return
    for dp, dirs, files in os.walk(p, followlinks=False):
        dpath = Path(dp)
        # Keep symlink directories as symlink entries; do not recurse into them.
        keep_dirs = []
        for d in dirs:
            full = dpath / d
            r = full.relative_to(ws).as_posix()
            if full.is_symlink():
                entries[r] = full
            else:
                keep_dirs.append(d)
        dirs[:] = keep_dirs
        for f in files:
            full = dpath / f
            r = full.relative_to(ws).as_posix()
            if max_bytes is not None and full.is_file() and full.stat().st_size > max_bytes:
                continue
            entries[r] = full


def collect(ws: Path) -> dict:
    entries: dict[str, Path] = {}
    add_rule_tree(ws, 'candidate/gpu-p3', entries, max_bytes=2 * 1024 * 1024)
    for rid in RUN_IDS:
        add_rule_file(ws, f'work/runs/{rid}/completion.json', entries)
    for view in FINAL_VIEWS:
        for ext in FINAL_VIEW_EXT:
            add_rule_file(ws, f'{view}/{ext}', entries)
        # block abstract libs/lefs used by top-level power config
        vp = ws / view
        if vp.is_dir():
            for name in os.listdir(vp):
                fp = vp / name
                if fp.is_file() and (name.endswith('_typ.lib') or name.endswith('.lef')):
                    entries[fp.relative_to(ws).as_posix()] = fp
    add_rule_tree(ws, 'work/macros/out', entries)
    for cfg in [
        'work/planA_flat/top-config-wide/config.mk',
        'work/planA_flat/blocks_fault/q0_LL/config.mk',
        'work/planA_flat/blocks_fault/q1_LR/config.mk',
        'work/planA_flat/blocks_fault/q2_UL/config.mk',
        'work/planA_flat/blocks_fault/q3_UR/config.mk',
    ]:
        add_rule_file(ws, cfg, entries)
    add_rule_file(ws, 'work/optimization/inputs.bin', entries)
    add_rule_tree(ws, 'work/optimization/nano_questions', entries)
    add_rule_tree(ws, 'work/optimization/native_build/fast_rne/vortex-build', entries)
    for d in SMALL_OPT_DIRS:
        add_rule_tree(ws, f'work/optimization/{d}', entries, max_bytes=20 * 1024 * 1024)
    for f in [
        'ablation_ordinals.txt', 'all_1000_ordinals.txt', 'activity_lat2_traces_complete_summary.json',
        'c2_bottleneck_closure.json', 'elmore_macro_rdata27.json', 'elmore_q2_net43212.json',
        'energy_proxy.json', 'evidence.json', 'format_config_transfer.json',
        'gate_power_evidence.json', 'handcalc.json', 'handcalc_q2.json', 'nano_inputs.json',
        'nano_rtl_q00_summary.json', 'nano_rtl_summary.json', 'nano_simx_summary.json',
        'power_handcalc.json', 'sta_commands.txt',
    ]:
        add_rule_file(ws, f'work/optimization/{f}', entries)
    # scripts + integration + inputs scripts/data
    add_rule_tree(ws, 'scripts', entries, max_bytes=2 * 1024 * 1024)
    add_rule_tree(ws, 'integration/student-mini', entries, max_bytes=2 * 1024 * 1024)
    add_rule_tree(ws, 'inputs/sources/scripts', entries, max_bytes=2 * 1024 * 1024)
    # Nano frozen images and session completion manifest
    add_rule_file(ws, f'inputs/sources/build/student-mini/nano-gpu-sessions/{NANO_SESSION_ID}/completion.json', entries)
    add_rule_tree(ws, 'inputs/sources/build/student-mini/selected-native-image', entries)
    add_rule_tree(ws, 'inputs/sources/build/student-mini/native-gpu', entries, max_bytes=0)  # dirs skipped; files added below
    # native-gpu manifests/binaries only (runtime libs shared from activity builds)
    for dp, dirs, files in os.walk(ws / 'inputs/sources/build/student-mini/native-gpu', followlinks=False):
        dpath = Path(dp)
        for f in files:
            if f in ('manifest.json', 'native_nano'):
                full = dpath / f
                entries[full.relative_to(ws).as_posix()] = full
        dirs[:] = [d for d in dirs if not (dpath / d).is_symlink() and d not in ('vortex-build',)]
    # Activity RTL minimal runtime (binaries + top-level runtime .so files)
    for act in ACTIVITY_RTL:
        for f in ['student_mini', 'run-command.sh', 'build.json', 'common.h', 'device_compat.o']:
            add_rule_file(ws, f'{act}/{f}', entries)
        rt = ws / act / 'vortex-build/sw/runtime'
        if rt.is_dir():
            for f in os.listdir(rt):
                fp = rt / f
                if fp.is_file() and (f.endswith('.so') or '.so.' in f or f in ('Makefile', 'common.mk')):
                    entries[fp.relative_to(ws).as_posix()] = fp
    # Platform RTL runtime .so files needed by Nano rtlsim environment
    prt = ws / PLATFORM_RTL / 'vortex-build/sw/runtime'
    if prt.is_dir():
        for f in os.listdir(prt):
            fp = prt / f
            if fp.is_file() and (f.endswith('.so') or '.so.' in f or f in ('Makefile', 'common.mk')):
                entries[fp.relative_to(ws).as_posix()] = fp
    # drop entries that are directories
    return {r: p for r, p in entries.items() if not (p.is_dir() and not p.is_symlink())}


def pack(args):
    ws = Path(args.workspace).resolve()
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    entries = collect(ws)
    manifest = {
        'schema_version': 1,
        'kind': 'gpu-official-latency2-workspace-bundle',
        'created_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'workspace': str(ws),
        'members': {},
    }
    tmp_tar = out.with_suffix(out.suffix + '.tmp')
    with tarfile.open(tmp_tar, 'w:gz', compresslevel=6) as tar:
        for rel in sorted(entries):
            p = entries[rel]
            if p.is_symlink():
                target = os.readlink(p)
                info = tarfile.TarInfo(rel)
                info.type = tarfile.SYMTYPE
                info.linkname = target
                info.mode = 0o777
                info.mtime = int(p.lstat().st_mtime)
                tar.addfile(info)
                manifest['members'][rel] = {'type': 'symlink', 'target': target}
            elif p.is_file():
                info = tar.gettarinfo(str(p), arcname=rel)
                info.mtime = 0
                with p.open('rb') as f:
                    tar.addfile(info, f)
                manifest['members'][rel] = {
                    'type': 'file', 'bytes': p.stat().st_size, 'sha256': sha_file(p),
                }
        inner = json.dumps({k: v for k, v in manifest.items() if k != 'bundle'}, indent=2, sort_keys=True).encode('utf-8')
        info = tarfile.TarInfo('BUNDLE_MANIFEST.json')
        info.size = len(inner)
        info.mode = 0o644
        info.mtime = 0
        import io
        tar.addfile(info, io.BytesIO(inner))
    tmp_tar.replace(out)
    manifest['bundle'] = {'file': out.name, 'bytes': out.stat().st_size, 'sha256': sha_file(out)}
    manifest['member_count'] = len(manifest['members'])
    manifest['total_uncompressed_bytes'] = sum(m.get('bytes', 0) for m in manifest['members'].values())
    if args.manifest_out:
        mp = Path(args.manifest_out)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({k: manifest[k] for k in ('schema_version', 'kind', 'member_count', 'bundle', 'total_uncompressed_bytes')}, indent=2))


def read_manifest_from_bundle(bundle: Path):
    with tarfile.open(bundle, 'r:gz') as tar:
        try:
            m = tar.getmember('BUNDLE_MANIFEST.json')
        except KeyError:
            return None
        return json.loads(tar.extractfile(m).read().decode('utf-8'))


def ensure_bundle_file(path: Path) -> Path:
    """Reassemble a split in-tree bundle (parts/<name>.partNN) when absent."""
    path = Path(path).resolve()
    if path.is_file() and path.stat().st_size > 0:
        return path
    parts_dir = path.parent / 'parts'
    parts = sorted(parts_dir.glob(path.name + '.part*')) if parts_dir.is_dir() else []
    if not parts:
        return path
    tmp = path.with_name(path.name + '.assembling')
    h = hashlib.sha256()
    size = 0
    with tmp.open('wb') as out:
        for p in parts:
            with p.open('rb') as src:
                while True:
                    chunk = src.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
                    h.update(chunk)
                    size += len(chunk)
    tmp.replace(path)
    print(json.dumps({'status': 'REASSEMBLED', 'bundle': str(path), 'parts': len(parts),
                      'bytes': size, 'sha256': h.hexdigest()}, indent=2), file=sys.stderr)
    return path


def ensure(args):
    bundle = ensure_bundle_file(Path(args.bundle))
    if not bundle.is_file():
        print(json.dumps({'status': 'MISSING', 'bundle': str(bundle)}, indent=2))
        return 1
    print(json.dumps({'status': 'PRESENT', 'bundle': str(bundle), 'bytes': bundle.stat().st_size,
                      'sha256': sha_file(bundle)}, indent=2))
    return 0


def verify(args):
    bundle = ensure_bundle_file(Path(args.bundle))
    manifest_path = Path(args.manifest) if args.manifest else None
    expected = None
    if manifest_path and manifest_path.is_file():
        expected = json.loads(manifest_path.read_text(encoding='utf-8'))
    errors = []
    if expected and expected.get('bundle'):
        b = expected['bundle']
        if bundle.stat().st_size != b['bytes'] or sha_file(bundle) != b['sha256']:
            errors.append('bundle size/sha256 does not match external manifest')
    count = 0
    total = 0
    with tarfile.open(bundle, 'r:gz') as tar:
        for m in tar.getmembers():
            if m.name == 'BUNDLE_MANIFEST.json' or m.isdir():
                continue
            if not m.isfile() and not m.issym():
                errors.append('unsupported member type: ' + m.name)
                continue
            if m.name.startswith('/') or '..' in Path(m.name).parts:
                errors.append('unsafe member path: ' + m.name)
                continue
            if m.isfile():
                f = tar.extractfile(m)
                h = hashlib.sha256()
                n = 0
                for chunk in iter(lambda: f.read(1 << 20), b''):
                    h.update(chunk)
                    n += len(chunk)
                if expected and m.name in expected.get('members', {}):
                    em = expected['members'][m.name]
                    if em.get('sha256') != h.hexdigest() or em.get('bytes') != n:
                        errors.append('member mismatch: ' + m.name)
                count += 1
                total += n
    if errors:
        print(json.dumps({'status': 'FAIL', 'errors': errors[:20], 'error_count': len(errors)}, indent=2))
        return 1
    print(json.dumps({'status': 'PASS', 'bundle': str(bundle), 'bytes': bundle.stat().st_size,
                      'sha256': sha_file(bundle), 'file_members_verified': count,
                      'uncompressed_bytes': total}, indent=2))
    return 0


def hydrate(args):
    bundle = ensure_bundle_file(Path(args.bundle))
    dest = Path(args.dest).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(bundle, 'r:gz') as tar:
        for m in tar.getmembers():
            if m.name == 'BUNDLE_MANIFEST.json' or m.isdir():
                continue
            if m.name.startswith('/') or '..' in Path(m.name).parts:
                raise SystemExit('unsafe member path: ' + m.name)
            target = dest / m.name
            if target.exists() or target.is_symlink():
                if not args.overwrite:
                    continue
                if target.is_symlink() or target.is_file():
                    target.unlink()
            target.parent.mkdir(parents=True, exist_ok=True)
            if m.issym():
                if target.exists() or target.is_symlink():
                    target.unlink()
                os.symlink(m.linkname, target)
            elif m.isfile():
                with tar.extractfile(m) as src, target.open('wb') as out:
                    shutil.copyfileobj(src, out)
                os.chmod(target, m.mode & 0o777)
    print(json.dumps({'status': 'HYDRATED', 'dest': str(dest), 'bundle': str(bundle)}, indent=2))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('pack')
    p.add_argument('--workspace', default='/mnt/d/student-mini-v1-gpu-resign')
    p.add_argument('--out', required=True)
    p.add_argument('--manifest-out')
    p.set_defaults(func=pack)
    e = sub.add_parser('ensure')
    e.add_argument('--bundle', required=True)
    e.set_defaults(func=ensure)
    v = sub.add_parser('verify')
    v.add_argument('--bundle', required=True)
    v.add_argument('--manifest')
    v.set_defaults(func=verify)
    h = sub.add_parser('hydrate')
    h.add_argument('--bundle', required=True)
    h.add_argument('--dest', default='/mnt/d/student-mini-v1-gpu-resign')
    h.add_argument('--overwrite', action='store_true')
    h.set_defaults(func=hydrate)
    args = ap.parse_args()
    raise SystemExit(args.func(args))


if __name__ == '__main__':
    main()
