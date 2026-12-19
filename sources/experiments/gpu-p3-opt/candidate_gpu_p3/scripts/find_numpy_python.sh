#!/usr/bin/env bash
for p in /usr/bin/python3 /usr/bin/python3.12 /usr/bin/python3.10 /home/qunqing/oss-cad-suite/bin/python3 /home/qunqing/or-deps/usr/bin/python3; do
  echo "== $p"
  "$p" -c 'import numpy; print(numpy.__version__)' 2>&1 | head -1
done
