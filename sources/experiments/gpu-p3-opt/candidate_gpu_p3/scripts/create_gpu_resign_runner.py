from pathlib import Path
src = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/scripts/run_student_mini_native_gpu.py')
dst = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/scripts/run_student_mini_native_gpu_resign.py')
text = src.read_text()
old = "vendor=Path('/mnt/d/open-soc-ai-labs-vortex')"
new = "vendor=Path('/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-src').resolve()"
assert text.count(old) == 1, text.count(old)
text = text.replace(old, new)
old_doc = '"""Serialized native Nano SimX execution, never wall-clock performance evidence."""'
new_doc = ('"""Serialized native Nano SimX execution, never wall-clock performance evidence.\n\n'
           'Resign variant: the packaged path /mnt/d/open-soc-ai-labs-vortex is a\n'
           'directory symlink, which the upstream configure script does not follow\n'
           'when it copies the build tree.  This variant binds the real source path\n'
           'and otherwise runs the identical producer.\n"""')
assert text.count(old_doc) == 1
text = text.replace(old_doc, new_doc)
dst.write_text(text)
print('wrote', dst, 'sha', __import__('hashlib').sha256(dst.read_bytes()).hexdigest())
