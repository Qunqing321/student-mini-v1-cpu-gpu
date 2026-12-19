#!/usr/bin/env python3
"""Record frozen Nano input image/manifest hashes and expected session identities."""
import hashlib
import json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
NANO = R / 'inputs/sources/build/student-mini/nano-gpu-sessions/b88c114e8246a301a2c6911c607fdf24f0c786a068f176b608f6590a71fb1580/completion.json'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    comp = json.loads(NANO.read_text())
    rows = []
    for q in comp['questions']:
        img = Path(q['image'])
        man = img / 'manifest.json'
        rows.append(dict(
            index=q['index'], question=q['question'], domain=q.get('domain'),
            image_dir=str(img), image_bin_sha256=sha(img / 'image.bin'),
            manifest_sha256=sha(man), manifest_size_bytes=man.stat().st_size,
            expected_gpu_session=q['gpu']['path'], expected_gpu_session_sha256=q['gpu']['sha256'],
        ))
    out = R / 'work/optimization/nano_inputs.json'
    out.write_text(json.dumps(dict(composition=str(NANO), questions=rows), indent=2) + '\n')
    print(out, len(rows))


if __name__ == '__main__':
    main()
