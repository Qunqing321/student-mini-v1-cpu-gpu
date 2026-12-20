from pathlib import Path
for name in ('clang', 'clang++'):
    p = Path('/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-tools/llvm-vortex-host/bin') / name
    p.write_text(p.read_text().replace('\r', ''))
    print(p, p.read_text().splitlines()[1][:60])
