p='/mnt/d/student-mini-v1-gpu-resign/inputs/sources/scripts/run_student_mini_gpu_platform_rtl.py'
s=open(p).read()
old="HIP_CLANG_PATH=str(TOOLS / 'llvm-vortex/bin')"
new="HIP_CLANG_PATH=str(TOOLS / 'llvm-vortex-host/bin')"
print('count', s.count(old))
s=s.replace(old,new)
open(p,'w').write(s)
