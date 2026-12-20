#!/usr/bin/env bash
echo "== ab740c / native-quality"
find /mnt/d /mnt/e /home/qunqing -maxdepth 12 \( -name 'ab740c0a*' -o -path '*native-quality*' \) 2>/dev/null | head -30
echo "== torch version"
wsl -e true
python3 -c "import torch,sys;print(torch.__version__, sys.version)" 2>&1 | head -3
echo "== original downloads dir"
ls -d /mnt/c/Users/admin/Downloads/open-soc-ai-labs 2>/dev/null || echo no-original
