#!/usr/bin/env bash
set -x
rm -rf /tmp/vxbuild
mkdir -p /tmp/vxbuild
cd /tmp/vxbuild
bash /mnt/d/open-soc-ai-labs-vortex/configure --xlen=32 --tooldir=/mnt/d/open-soc-ai-labs-vortex-tools --osversion=ubuntu/focal --prefix=/tmp/vxinstall > /tmp/vxconfigure.out 2>&1
echo rc=$?
tail -10 /tmp/vxconfigure.out
find /tmp/vxbuild -maxdepth 3 -type d | sort | head -40
