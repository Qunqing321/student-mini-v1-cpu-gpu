#!/usr/bin/env bash
P=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/native-gpu/f590ee5605b8c26e42a7d7ed36d9c7eeacee222ba0a629c2ed95e9c550dfd6a9
IMG=$(python3 -c "import json;print(json.load(open('$P/manifest.json'))['image_directory']+'/image.bin')")
echo "IMG=$IMG"
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:/usr/bin:/bin:/usr/local/bin:/usr/sbin:/sbin
export HIPCC_FLAGS="-idirafter /home/qunqing/hosttools/root/usr/include/c++/15 -idirafter /home/qunqing/hosttools/root/usr/include/x86_64-linux-gnu/c++/15 -idirafter /home/qunqing/hosttools/root/usr/include -idirafter /home/qunqing/hosttools/root/usr/include/x86_64-linux-gnu -B/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu -B/home/qunqing/hosttools/root/usr/lib/gcc/x86_64-linux-gnu/15 -L/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu -L/home/qunqing/hosttools/root/usr/lib/gcc/x86_64-linux-gnu/15"
export HIP_CLANG_PATH=/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex/bin
export LD_LIBRARY_PATH=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex/lib:/mnt/d/open-soc-ai-labs-vortex-tools/chipstar/lib:/mnt/d/open-soc-ai-labs-vortex-tools/pocl/lib
cd "$P"
timeout 3600 make -j2 run-simx THREADS=2 OPTS="$IMG" > /mnt/d/student-mini-v1-gpu-resign/work/nano-simx-test.log 2>&1
echo rc=$?
tail -30 /mnt/d/student-mini-v1-gpu-resign/work/nano-simx-test.log
