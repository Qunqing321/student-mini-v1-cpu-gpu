#!/usr/bin/env bash
echo "== qat files"
find /mnt/d /mnt/e /home/qunqing -name 'qat.npz' -o -name 'qat.pt' 2>/dev/null | head -40
echo "== all native-nano candidate dirs"
find /mnt/d /mnt/e /home/qunqing -path '*native-nano*' -name 'candidate.json' 2>/dev/null | head -40
echo "== checkpoint-selection"
cat /mnt/d/student-mini-v1-cpu-gpu/sources/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/checkpoint-selection.json
