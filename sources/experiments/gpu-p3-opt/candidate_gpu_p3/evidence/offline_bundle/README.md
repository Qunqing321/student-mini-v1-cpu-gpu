# GPU offline minimal workspace bundle manifest

`workspace_bundle_manifest.json` records the exact size, SHA-256 and every member
(relative path, bytes, SHA-256 or symlink target) of the compressed minimal
workspace overlay used by:

In-tree delivered archive (split into <100 MB parts for git transport):
- Assembled path: `evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz`
- Git-tracked parts: `evidence/offline_bundle/parts/gpu_official_latency2_workspace_bundle.tar.gz.part00` .. `.part08`
  (nine parts, each <= 90,000,000 bytes; concatenate in sorted order to obtain the archive)
- Assembled size **759,102,796 bytes**, SHA-256
  **`a8b8524c9cf77b871b92f26eed337e1f94126be8f77dbf1c652ed1673d6d2166`**
  (14,211 members; 14,197 regular files verified, 4,015,628,056 bytes uncompressed;
  `gpu_offline_bundle.py verify --manifest ...` returns `status: PASS`).
- The assembled archive is intentionally ignored by git (`.gitignore`) to respect
  GitHub's 100 MB per-file limit; on a clean clone `one_click_reproduce_gpu.sh` /
  `gpu_offline_bundle.py ensure` automatically reassembles it from `parts/` and
  verifies its size/SHA-256 before hydrate.

The archive is now shipped inside the work package, so a clean checkout needs no
external `/mnt/e` copy. `one_click_reproduce_gpu.sh` (and the repository-root
`reproduce_latest.sh`) auto-detects this file (or reassembles it from `parts/`),
verifies its size/SHA-256 against `workspace_bundle_manifest.json`, hydrates it
to the canonical workspace path `/mnt/d/student-mini-v1-gpu-resign` when absent,
and then runs the pinned cleanroom check/bootstrap (`GPU_BOOTSTRAP=auto` default)
plus the full official latency-2 chain.

Commands:

```bash
# Explicitly reassemble the split in-tree archive (also done automatically by one-click):
python3 sources/experiments/gpu-p3-opt/candidate_gpu_p3/scripts/gpu_offline_bundle.py \
  ensure --bundle sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz
# In-tree archive auto-detected / reassembled (no --bundle needed):
bash sources/experiments/gpu-p3-opt/candidate_gpu_p3/one_click_reproduce_gpu.sh --full
# or full CPU + GPU from the repository root:
bash reproduce_latest.sh --full
# optional explicit external bundle override:
bash one_click_reproduce_gpu.sh --full --bundle /path/gpu_official_latency2_workspace_bundle.tar.gz
```

The root `Dockerfile` defaults to minimal-tool CPU replay + GPU staged checks
(`GPU_FULL_CHAIN=0`) so it works without EDA tooling; build with
`--build-arg GPU_FULL_CHAIN=auto` to opt into the full GPU chain (requires the
pinned EDA tools/network and OpenROAD deb URL as documented in GPU_REPORT §1.3).
Recreate the archive from any full workspace with:

```bash
python3 scripts/gpu_offline_bundle.py pack \
  --workspace /mnt/d/student-mini-v1-gpu-resign \
  --out /path/gpu_official_latency2_workspace_bundle.tar.gz \
  --manifest-out evidence/offline_bundle/workspace_bundle_manifest.json
```

`verify` checks the archive against this manifest before `hydrate` extracts it to
`/mnt/d/student-mini-v1-gpu-resign` (the canonical path hardcoded by the frozen
official helper scripts). `cleanroom_bootstrap.sh` checks the pinned
OpenROAD/OpenSTA/Yosys/OpenRAM/PDK/Vortex tools; in the full one-click path a
failed check automatically runs `bootstrap --install-system` unless
`GPU_BOOTSTRAP=0` is set (OpenROAD deb can be supplied via `OPENROAD_DEB` or
`OPENROAD_DEB_URL`, per `GPU_REPORT.md` §1.3).
