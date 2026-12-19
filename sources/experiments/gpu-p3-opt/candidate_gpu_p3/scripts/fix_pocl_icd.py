from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-tools/pocl/etc/OpenCL/vendors/pocl.icd')
p.write_text('/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-tools/pocl/lib/libpocl.so.2.14.0\n')
print(repr(p.read_text()))
