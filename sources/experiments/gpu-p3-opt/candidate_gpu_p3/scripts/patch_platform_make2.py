p='/mnt/d/student-mini-v1-gpu-resign/inputs/sources/scripts/run_student_mini_gpu_platform_rtl.py'
s=open(p).read()
old="['/usr/bin/make'"
new="['/home/qunqing/hosttools/bin/make'"
print('count', s.count(old))
s=s.replace(old,new)
open(p,'w').write(s)
