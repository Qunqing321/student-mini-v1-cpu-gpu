p='/mnt/d/student-mini-v1-gpu-resign/inputs/sources/scripts/run_student_mini_native_gpu.py'
s=open(p).read()
print('make count', s.count("['make'"))
s=s.replace("['make'", "['/home/qunqing/hosttools/bin/make'")
s=s.replace("Path('/mnt/e/open-soc-ai-labs-temp/persistent-ppa/matrix.lock')", "Path('/tmp/student-mini-nano.lock')")
open(p,'w').write(s)
