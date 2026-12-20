#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/native-gpu/f590ee5605b8c26e42a7d7ed36d9c7eeacee222ba0a629c2ed95e9c550dfd6a9
R=$W/simx-cefe0404158bedfd5abbad978905b6f9e036362f1df585221add23ee92e8d469
echo "== configure.log"
wc -c "$R/configure.log"; tail -60 "$R/configure.log"
echo "== build dir"
ls -la "$W"/vortex-build 2>&1 | head -30
echo "== simx dir"
ls -la "$R" | head -20
echo "== completion"
cat "$R/completion.json"
echo "== vendor configure help"
head -40 /mnt/d/open-soc-ai-labs-vortex/configure
echo "== vendor git"
git -C /mnt/d/open-soc-ai-labs-vortex log -1 --oneline 2>&1
echo "== third_party vortex"
ls -d /mnt/d/student-mini-v1-gpu-resign/third_party/vortex-src 2>&1
