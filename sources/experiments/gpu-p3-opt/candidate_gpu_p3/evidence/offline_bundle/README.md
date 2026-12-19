# GPU offline minimal workspace bundle manifest

`workspace_bundle_manifest.json` records the exact size, SHA-256 and every member
(relative path, bytes, SHA-256 or symlink target) of the compressed minimal
workspace overlay used by:

Recorded archive (kept outside the git tree due to size):
`/mnt/e/planA_gate_lat2_full/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz`
= **759,102,796 bytes**, SHA-256
**`a8b8524c9cf77b871b92f26eed337e1f94126be8f77dbf1c652ed1673d6d2166`**
(14,211 members; 14,197 regular files verified, 4,015,628,056 bytes uncompressed;
`gpu_offline_bundle.py verify --manifest ...` returns `status: PASS`).

Commands:

```bash
bash one_click_reproduce_gpu.sh --full --bundle /path/gpu_official_latency2_workspace_bundle.tar.gz
# or
GPU_FINAL_VIEW_BUNDLE=/path/gpu_official_latency2_workspace_bundle.tar.gz \
  bash reproduce_latest.sh --full
```

The archive itself is intentionally kept outside the git tree because the five
final views (`6_final.{v,sdc,spef,odb}` + block abstract libs) are several GB
uncompressed and exceed the package size budget.  Recreate it from any full
workspace with:

```bash
python3 scripts/gpu_offline_bundle.py pack \
  --workspace /mnt/d/student-mini-v1-gpu-resign \
  --out /path/gpu_official_latency2_workspace_bundle.tar.gz \
  --manifest-out evidence/offline_bundle/workspace_bundle_manifest.json
```

`verify` checks the archive against this manifest before `hydrate` extracts it to
`/mnt/d/student-mini-v1-gpu-resign` (the canonical path hardcoded by the frozen
official helper scripts).  `cleanroom_bootstrap.sh` still checks/downloads the
pinned OpenROAD/ORSTA/Yosys/OpenRAM/Vortex tools and PDK per `GPU_REPORT.md` §1.3.
