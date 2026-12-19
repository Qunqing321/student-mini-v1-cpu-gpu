#!/usr/bin/env bash
echo "== torch installs"
find /home/qunqing /opt /mnt/d /mnt/c/Users/gg060 -type f -path '*/torch/version.py' 2>/dev/null | head -20
echo "== torch wheels"
find /home/qunqing /mnt/d /mnt/c/Users/gg060 -iname 'torch*.whl' -o -iname 'torch*.tar.gz' 2>/dev/null | head -20
echo "== uv python list"
/home/qunqing/.local/bin/uv python list 2>/dev/null | head -20
echo "== pip index torch"
python3 -m pip index versions torch 2>&1 | head -8
