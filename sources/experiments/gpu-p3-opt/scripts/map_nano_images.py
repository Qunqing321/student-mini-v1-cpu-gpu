import json
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
base = R / 'inputs/sources/build/student-mini/native-gpu'
completion = json.load(open(R / 'inputs/sources/build/student-mini/nano-gpu-sessions/b88c114e8246a301a2c6911c607fdf24f0c786a068f176b608f6590a71fb1580/completion.json'))
imgs = {q['image']: q['index'] for q in completion['questions']}
for d in sorted(base.iterdir()):
    if not d.is_dir():
        continue
    m = d / 'manifest.json'
    if not m.is_file():
        continue
    man = json.loads(m.read_text())
    img = man['image_directory']
    print(d.name, imgs.get(img), Path(img).name[:12], (d / 'native_nano').is_file())
