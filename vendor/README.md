# Bundled OpenROAD package (A4.1 clean-machine bootstrapping)

`openroad_26Q2-1164-g08f67ee5ec_amd64.deb` is the pinned Ubuntu amd64 OpenROAD/OpenSTA
package used by the GPU official latency-2 clean-room chain.

- Package: `openroad` version `26Q2-1164-g08f67ee5ec`
- Size: 63,800,256 bytes
- SHA-256: `f3f1eeaa18f327503f72cc45dcef5b1514ec2e89726ec53b4553bf4f951168a3`
- Contents include `usr/bin/openroad` (OpenROAD 26Q2) and `usr/bin/sta` (OpenSTA 3.1.0).

How it is used:

- `one_click_reproduce_gpu.sh --full` / `reproduce_latest.sh --full` automatically
  export `OPENROAD_DEB=<this file>` when no `OPENROAD_DEB` is already set, and on
  apt-based clean machines install the OpenROAD runtime shared-library dependencies
  before running `cleanroom_bootstrap.sh bootstrap --install-system`.
- `sources/experiments/gpu-p3-opt/candidate_gpu_p3/scripts/cleanroom_bootstrap.sh`
  also falls back to this file when `/home/qunqing/openroad.deb` and
  `OPENROAD_DEB`/`OPENROAD_DEB_URL` are absent.
- The deb is SHA-256 verified before `dpkg-deb -x` extraction into
  `OPENROAD_DEB_DIR` (default `/home/qunqing/openroad-deb`).

Other bootstrap inputs (ORFS/OpenRAM git commits, Yosys oss-cad-suite, Vortex split
parts, sky130 PDK) are downloaded/verified by `cleanroom_bootstrap.sh` from pinned
upstream URLs/manifests. If network access is unavailable, provide them through the
documented environment variables (`OPENROAD_DEB`, `ORFS_DIR`, `OPENRAM_DIR`,
`OSS_CAD_SUITE_TARBALL`, `CIEL`, etc.) or pre-provision the documented paths.
