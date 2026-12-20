#!/usr/bin/env bash
# Clean-room bootstrap / environment validator for the GPU P3 deliverable.
#
# Usage:
#   scripts/cleanroom_bootstrap.sh check       # validate pinned tools, inputs and final views
#   scripts/cleanroom_bootstrap.sh bootstrap   # install/reconstruct missing pinned pieces, then validate
#   scripts/cleanroom_bootstrap.sh all         # bootstrap + reproduce_gpu_optimization.sh official
#   scripts/cleanroom_bootstrap.sh bootstrap --rebuild-physical   # rebuild top/q0..q3 ORFS views first (hours)
#
# Pinned dependency versions (see GPU_REPORT.md section 1.3):
#   ORFS       https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts.git @ aabf2a397059704f68ddafe7e2c8bd1a0e7c65f5
#   OpenROAD   openroad 26Q2-1164-g08f67ee5ec (amdgpu-free Ubuntu deb package)
#   OpenSTA    3.1.0 (bundled in /home/qunqing/openroad-deb/usr/bin/sta)
#   Yosys      0.71+185 (git 0511be530; /home/qunqing/oss-cad-suite/bin/yosys)
#   OpenRAM    https://github.com/VLSIDA/OpenRAM.git @ b2b069ce119d1488cbe6883b2240bceb5c7ce29a
#   PDK        sky130A CIEL version 120b0bd69c745825a0b8b76f364043a1cd08bb6a
#   Vortex     v3.0.1 source/toolchain split parts under third_party/ (SHA-1 manifest
#              third_party/download-lists/all-sha.txt; assembled by scripts/assemble_toolchain.sh)
#
# Heavy external tool packages (OpenROAD deb, Yosys oss-cad-suite, Vortex toolchain parts,
# read-only frozen source package D:\student-mini-v1-cpu-gpu) can be supplied through the
# environment variables below or pre-provisioned in the documented /home/qunqing and
# /mnt/d paths; missing pieces are reported with the exact expected path/hash.
set -euo pipefail
MODE=${1:-check}
shift || true
INSTALL_SYSTEM=0
REBUILD_PHYSICAL=0
for arg in "$@"; do
  case "$arg" in
    --install-system) INSTALL_SYSTEM=1 ;;
    --rebuild-physical) REBUILD_PHYSICAL=1 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_ROOT="$(cd "$R/../../../.." 2>/dev/null && pwd || true)"
PKG_OPENROAD_DEB="$REPO_ROOT/vendor/openroad_26Q2-1164-g08f67ee5ec_amd64.deb"
CANON=/mnt/d/student-mini-v1-gpu-resign
if [ "$R" != "$CANON" ]; then
  echo "NOTE: helper Python scripts use the canonical workspace path $CANON; bind-mount or clone there." >&2
fi
ORFS_DIR=${ORFS_DIR:-/home/qunqing/orfs-aabf2a}
OPENRAM_DIR=${OPENRAM_DIR:-/home/qunqing/openram-locked}
OPENROAD_DEB_DIR=${OPENROAD_DEB_DIR:-/home/qunqing/openroad-deb}
OR_DEPS_ROOT=${OR_DEPS_ROOT:-/home/qunqing/or-deps}
YOSYS_ROOT=${YOSYS_ROOT:-/home/qunqing/oss-cad-suite}
CIEL=${CIEL:-/home/qunqing/venv-openram/bin/ciel}
TOOLS_LINK=/mnt/d/open-soc-ai-labs-vortex-tools
VORTEX_LINK=/mnt/d/open-soc-ai-labs-vortex
LAT2_BASE=${GPU_LAT2_BASE:-/mnt/e/planA_gate_lat2_full}
NANO_TRACES=${GPU_NANO_TRACES:-/mnt/e/planA_nano_traces}
if [ -f "$R/scripts/env.sh" ]; then
  # shellcheck disable=SC1091
  source "$R/scripts/env.sh"
fi
export PATH="/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:$PATH"
ORFS_COMMIT=aabf2a397059704f68ddafe7e2c8bd1a0e7c65f5
OPENRAM_COMMIT=b2b069ce119d1488cbe6883b2240bceb5c7ce29a
PDK_VERSION=120b0bd69c745825a0b8b76f364043a1cd08bb6a
YOSYS_VERSION=20261202
YOSYS_URL=${OSS_CAD_SUITE_URL:-https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-12-02/oss-cad-suite-linux-x64-20261202.tgz}
VORTEX_SRC_COMMIT=7fe19369587c087f902c3e2bc2add612aa910a95
VORTEX_SRC_URL=${VORTEX_SRC_URL:-https://github.com/vortexgpgpu/vortex/archive/7fe19369587c087f902c3e2bc2add612aa910a95.tar.gz}
VORTEX_PREBUILT_COMMIT=203a9ec5a05930e126338e4d411913844d861b35
VORTEX_PREBUILT_URL=${VORTEX_PREBUILT_URL:-https://github.com/vortexgpgpu/vortex-toolchain-prebuilt/archive/203a9ec5a05930e126338e4d411913844d861b35.tar.gz}
OPENROAD_DEB_SHA256=f3f1eeaa18f327503f72cc45dcef5b1514ec2e89726ec53b4553bf4f951168a3
MANIFEST_DIR="$R/scripts/cleanroom_manifests"
FROZEN_SRC=${STUDENT_MINI_FROZEN_SRC:-/mnt/d/student-mini-v1-cpu-gpu}

say() { echo "[cleanroom] $*"; }
die() { echo "[cleanroom][ERROR] $*" >&2; exit 1; }

install_system_packages() {
  local pkgs="build-essential git python3 python3-pip curl wget unzip bzip2 xz-utils ca-certificates tcl8.6 libtcl8.6 tk8.6 libbz2-1.0 libgomp1 libopengl0 libpython3.12t64 libqt5charts5 libqt5core5t64 libqt5gui5t64 libqt5widgets5t64 libyaml-cpp0.8 tcl-tclreadline"
  if [ "$INSTALL_SYSTEM" != 1 ] && [ "$(id -u)" != 0 ]; then
    return 0
  fi
  say "installing base apt packages (requires network/root): $pkgs"
  if [ "$(id -u)" = 0 ]; then
    apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y $pkgs
  elif sudo -n true 2>/dev/null; then
    sudo apt-get update && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y $pkgs
  else
    die "base apt packages missing and passwordless sudo unavailable; run: sudo scripts/cleanroom_bootstrap.sh bootstrap --install-system"
  fi
}

check_base_commands() {
  local missing=()
  for c in git python3 g++ make tar bzip2 xz curl; do command -v "$c" >/dev/null 2>&1 || missing+=("$c"); done
  if [ ${#missing[@]} -gt 0 ]; then
    if [ "$MODE" = "check" ]; then die "missing base commands: ${missing[*]}"; else install_system_packages; fi
  fi
}

ensure_git_repo() {
  local dir=$1 url=$2 commit=$3 name=$4
  if [ -d "$dir/.git" ]; then
    local got; got=$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)
    if [ "$got" != "$commit" ]; then
      if [ "$MODE" = "bootstrap" ]; then
        say "$name: checking out pinned $commit (was $got)"
        git -C "$dir" fetch --all --tags
        git -C "$dir" checkout "$commit"
      else
        die "$name at $dir is $got, expected pinned $commit"
      fi
    fi
  elif [ -e "$dir" ]; then
    die "$name path exists without .git: $dir"
  else
    if [ "$MODE" = "check" ]; then die "$name missing: $dir"; fi
    say "cloning $name from $url @ $commit"
    mkdir -p "$(dirname "$dir")"
    git clone "$url" "$dir"
    git -C "$dir" checkout "$commit"
  fi
  say "$name OK @ $(git -C "$dir" rev-parse HEAD)"
}

ensure_openroad() {
  local openroad="$OPENROAD_DEB_DIR/usr/bin/openroad" sta="$OPENROAD_DEB_DIR/usr/bin/sta"
  if [ ! -x "$openroad" ] || [ ! -x "$sta" ]; then
    if [ "$MODE" = "check" ]; then die "OpenROAD/OpenSTA missing under $OPENROAD_DEB_DIR"; fi
    local deb=${OPENROAD_DEB:-}
    if [ -z "$deb" ] && [ -f "$PKG_OPENROAD_DEB" ]; then deb="$PKG_OPENROAD_DEB"; fi
    if [ -z "$deb" ] && [ -f /home/qunqing/openroad.deb ]; then deb=/home/qunqing/openroad.deb; fi
    if [ -z "$deb" ] && [ -n "${OPENROAD_DEB_URL:-}" ]; then
      deb=/tmp/openroad.deb
      say "downloading OpenROAD 26Q2-1164-g08f67ee5ec from $OPENROAD_DEB_URL"
      curl -fL --retry 3 "$OPENROAD_DEB_URL" -o "$deb"
    fi
    if [ -n "$deb" ] && [ -f "$deb" ]; then
      local got; got=$(sha256sum "$deb" | awk '{print $1}')
      [ "$got" = "$OPENROAD_DEB_SHA256" ] || die "OpenROAD deb SHA-256 mismatch: got $got expected $OPENROAD_DEB_SHA256"
      say "extracting verified OpenROAD 26Q2 deb from $deb"
      mkdir -p "$OPENROAD_DEB_DIR"
      dpkg-deb -x "$deb" "$OPENROAD_DEB_DIR"
    else
      die "OpenROAD 26Q2-1164-g08f67ee5ec (sha256 $OPENROAD_DEB_SHA256) not installed. Provide OPENROAD_DEB=/path/to/openroad.deb or OPENROAD_DEB_URL=https://... then re-run bootstrap."
    fi
  fi
  if [ ! -d "$OR_DEPS_ROOT/usr/lib/x86_64-linux-gnu" ]; then
    if [ "$MODE" = "check" ]; then die "OpenROAD runtime deps missing: $OR_DEPS_ROOT"; fi
    say "OpenROAD runtime deps root missing; creating compatibility layout for system libraries"
    mkdir -p "$OR_DEPS_ROOT/usr/lib/x86_64-linux-gnu" "$OR_DEPS_ROOT/usr/share/tcltk"
    if [ -d /usr/share/tcltk/tcl8.6 ] && [ ! -e "$OR_DEPS_ROOT/usr/share/tcltk/tcl8.6" ]; then
      ln -s /usr/share/tcltk/tcl8.6 "$OR_DEPS_ROOT/usr/share/tcltk/tcl8.6"
    fi
    say "ensure the OpenROAD deb runtime libraries (libtcl8.6, libqt5*, etc.) are installed via apt; see GPU_REPORT.md section 1.3"
  fi
  say "OpenROAD/OpenSTA present under $OPENROAD_DEB_DIR (OpenROAD sha256 pinned $OPENROAD_DEB_SHA256)"
}

ensure_yosys() {
  local yosys="$YOSYS_ROOT/bin/yosys"
  if [ ! -x "$yosys" ]; then
    if [ "$MODE" = "check" ]; then die "Yosys 0.71+185 (oss-cad-suite $YOSYS_VERSION) missing: $yosys"; fi
    local tb=${OSS_CAD_SUITE_TARBALL:-}
    if [ -z "$tb" ]; then
      tb=/tmp/oss-cad-suite-$YOSYS_VERSION.tgz
      say "downloading oss-cad-suite $YOSYS_VERSION from $YOSYS_URL"
      curl -fL --retry 3 "$YOSYS_URL" -o "$tb"
    fi
    [ -f "$tb" ] || die "OSS CAD Suite tarball not found: $tb"
    say "extracting oss-cad-suite from $tb"
    mkdir -p "$(dirname "$YOSYS_ROOT")"
    tar -xzf "$tb" -C "$(dirname "$YOSYS_ROOT")"
    [ -x "$yosys" ] || die "extracted archive did not provide $yosys"
  fi
  [ "$(cat "$YOSYS_ROOT/VERSION" 2>/dev/null | tr -d '[:space:]')" = "$YOSYS_VERSION" ] || die "Yosys root version mismatch (expected $YOSYS_VERSION)"
  "$yosys" -V | head -1
  say "Yosys OK (oss-cad-suite $YOSYS_VERSION)"
}

ensure_pdk() {
  if [ ! -e /home/qunqing/.ciel/sky130A ] && [ ! -e /home/qunqing/.ciel/ciel/sky130/versions/$PDK_VERSION/sky130A ]; then
    if [ "$MODE" = "check" ]; then die "sky130A PDK $PDK_VERSION missing under /home/qunqing/.ciel"; fi
    [ -x "$CIEL" ] || die "ciel CLI not found: $CIEL"
    say "enabling sky130A PDK version $PDK_VERSION via ciel"
    "$CIEL" enable --pdk-root /home/qunqing/.ciel --pdk-family sky130 "$PDK_VERSION"
  fi
  say "sky130A PDK OK ($PDK_VERSION)"
}

ensure_vortex_toolchain() {
  mkdir -p "$R/third_party"
  if [ ! -d "$R/third_party/vortex-src" ]; then
    if [ "$MODE" = "check" ]; then
      die "Vortex 3.0 source missing: third_party/vortex-src (pinned commit $VORTEX_SRC_COMMIT)"
    fi
    if [ -f "$R/third_party/vortex-src.tar.gz" ]; then
      tar -xzf "$R/third_party/vortex-src.tar.gz" -C "$R/third_party"
    elif [ -d "$R/third_party/vortex-src" ]; then
      :
    else
      say "downloading Vortex source commit $VORTEX_SRC_COMMIT"
      tmp=$(mktemp -d)
      curl -fL --retry 3 "$VORTEX_SRC_URL" -o "$tmp/src.tar.gz"
      tar -xzf "$tmp/src.tar.gz" -C "$tmp"
      srcroot=$(find "$tmp" -maxdepth 1 -mindepth 1 -type d | head -1)
      mv "$srcroot" "$R/third_party/vortex-src"
      rm -rf "$tmp"
    fi
  fi
  [ -d "$R/third_party/vortex-src" ] || die "Vortex 3.0 source missing: third_party/vortex-src"
  grep -q 'VORTEX_VERSION=3.0' "$R/third_party/vortex-src/VERSION" 2>/dev/null || die "unexpected Vortex source VERSION (expected VORTEX_VERSION=3.0 / TOOLCHAIN_REV=v3.0.1)"
  mkdir -p "$R/third_party/download-lists"
  for mf in all-sha.txt all.txt; do
    if [ ! -f "$R/third_party/download-lists/$mf" ] && [ -f "$MANIFEST_DIR/$mf" ]; then
      cp "$MANIFEST_DIR/$mf" "$R/third_party/download-lists/$mf"
    fi
  done
  local manifest="$R/third_party/download-lists/all-sha.txt"
  local sizemanifest="$R/third_party/download-lists/all.txt"
  [ -f "$manifest" ] || die "Vortex toolchain SHA-1 manifest missing: $manifest"
  local parts_dir="$R/third_party/toolchain-parts"
  local missing_parts=0
  while IFS='|' read -r rel _size; do
    rel=${rel%$'\r'}; [ -z "$rel" ] && continue
    [ -f "$parts_dir/$rel" ] || missing_parts=1
  done < "$sizemanifest"
  if [ "$missing_parts" = 1 ]; then
    if [ "$MODE" = "check" ]; then die "Vortex toolchain split parts missing under $parts_dir (manifest $sizemanifest)"; fi
    say "downloading Vortex prebuilt toolchain commit $VORTEX_PREBUILT_COMMIT"
    tmp=$(mktemp -d)
    curl -fL --retry 3 "$VORTEX_PREBUILT_URL" -o "$tmp/prebuilt.tar.gz"
    tar -xzf "$tmp/prebuilt.tar.gz" -C "$tmp"
    root=$(find "$tmp" -maxdepth 1 -mindepth 1 -type d | head -1)
    while IFS='|' read -r rel size; do
      rel=${rel%$'\r'}; size=${size%$'\r'}; [ -z "$rel" ] && continue
      [ -f "$root/$rel" ] || die "prebuilt archive missing $rel"
      [ "$(stat -c %s "$root/$rel")" = "$size" ] || die "size mismatch for $rel"
      mkdir -p "$parts_dir/$(dirname "$rel")"
      cp "$root/$rel" "$parts_dir/$rel"
    done < "$sizemanifest"
    rm -rf "$tmp"
  fi
  say "verifying Vortex v3.0.1 toolchain split parts (SHA-1 manifest)"
  (cd "$R" && bash scripts/verify_parts.sh) | tee /tmp/vortex_parts_check.log
  grep -q '^BAD ' /tmp/vortex_parts_check.log && die "Vortex toolchain part SHA-1 mismatch"
  for pkg in verilator riscv32-gnu-toolchain llvm-vortex chipstar pocl mesa-vortex sv2v libc32 libcrt32 llvm-vortex-host; do
    [ -e "$R/third_party/vortex-tools/$pkg" ] || [ "$MODE" = "bootstrap" ] || [ "$MODE" = "all" ] || die "missing toolchain component third_party/vortex-tools/$pkg (run bootstrap)"
  done
  if [ "$MODE" = "bootstrap" ] || [ "$MODE" = "all" ]; then
    if [ ! -e "$R/third_party/vortex-tools/verilator/bin/verilator" ]; then bash "$R/scripts/assemble_toolchain.sh"; fi
  fi
  for pkg in verilator riscv32-gnu-toolchain llvm-vortex chipstar pocl mesa-vortex sv2v libc32 libcrt32 llvm-vortex-host; do
    [ -e "$R/third_party/vortex-tools/$pkg" ] || die "missing toolchain component third_party/vortex-tools/$pkg after bootstrap"
  done
  if [ ! -e "$TOOLS_LINK" ]; then
    [ "$MODE" = "bootstrap" ] || die "missing symlink $TOOLS_LINK -> third_party/vortex-tools"
    ln -s "$R/third_party/vortex-tools" "$TOOLS_LINK"
  fi
  if [ ! -e "$VORTEX_LINK" ]; then
    [ "$MODE" = "bootstrap" ] || die "missing symlink $VORTEX_LINK -> third_party/vortex-src"
    ln -s "$R/third_party/vortex-src" "$VORTEX_LINK"
  fi
  say "Vortex v3.0.1 toolchain OK"
}

verify_final_views() {
  for f in \
    work/runs/0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905/completion.json \
    work/runs/d451f828f1b9c90801d9722a53eb3855a4eda0e236433f8c33dda3e16661818f/completion.json \
    work/runs/1917caf721293cfc049bed7f9ab9b0adfe22cda3521a6a4afd4cd2c63befd0fa/completion.json \
    work/runs/8a51a85eff141b9e290d8775ce2aba40466b16c6153a25b7c661b1725e071fe7/completion.json \
    work/runs/3050f1ae9b32d77f8e353dc5dc5d0d299c11a7252f36f44cef8e9c7888993b33/completion.json; do
    [ -f "$R/$f" ] || die "official physical completion missing: $f"
  done
  local top view
  for spec in "top:work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-0bd83ac5a5f70e13" \
              "q0:work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-c863e9f38d0713b6" \
              "q1:work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-35f0066d46ff759a" \
              "q2:work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a" \
              "q3:work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-267adda3ab6e476a"; do
    name=${spec%%:*}; view=${spec#*:}
    for ext in v sdc spef; do
      [ -f "$R/$view/6_final.$ext" ] || die "official final view missing: $view/6_final.$ext"
    done
    [ "$name" = top ] || [ -f "$R/$view/6_final.odb" ] || die "missing $view/6_final.odb"
  done
  [ -f "$R/work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib" ] || die "macro views missing under work/macros/out"
  say "official latency-2 final views and macro views OK"
}

ensure_inputs_and_views() {
  [ -d "$R/candidate/gpu-p3" ] || die "candidate sources missing"
  [ -f "$R/work/optimization/inputs.bin" ] || die "frozen input image missing: work/optimization/inputs.bin (copy from frozen deliverable tree)"
  [ -d "$FROZEN_SRC" ] || die "read-only frozen source package missing: $FROZEN_SRC (required for golden gpu.jsonl and Nano model/images)"
  [ -f "$FROZEN_SRC/data/records/gpu.jsonl" ] || die "golden records missing: $FROZEN_SRC/data/records/gpu.jsonl"
  [ -f "$R/work/optimization/nano_inputs.json" ] || die "Nano frozen input manifest missing"
  mkdir -p "$LAT2_BASE" "$NANO_TRACES"
  say "frozen task inputs and Nano manifest OK"
  if [ "$REBUILD_PHYSICAL" = 1 ]; then
    say "final-view reuse check deferred: --rebuild-physical will rebuild top/q0..q3 first"
  else
    verify_final_views
  fi
}

rebuild_physical_if_requested() {
  [ "$REBUILD_PHYSICAL" = 1 ] || return 0
  say "physical rebuild requested: running locked ORFS/OpenROAD physical flow (very slow; hours)"
  for spec in "q0_LL:8" "q1_LR:8" "q2_UL:17" "q3_UR:4"; do
    local name=${spec%%:*} macros=${spec#*:}
    [ -f "$R/work/planA_flat/blocks_fault/$name/config.mk" ] || die "physical block config missing: work/planA_flat/blocks_fault/$name/config.mk"
    python3 "$R/scripts/run_student_mini_platform_physical.py" --platform gpu-block --abstract \
      --config "$R/work/planA_flat/blocks_fault/$name/config.mk" \
      --parent "$R/work/planA_flat/partition_fault/completion.json" \
      --expected-macros "$macros" --timeout 86400 --antenna-rounds 12 \
      --fresh-drt --post-route-eco --eco-passes 2
  done
  [ -f "$R/work/planA_flat/top-config-wide/config.mk" ] || die "top physical config missing: work/planA_flat/top-config-wide/config.mk"
  python3 "$R/scripts/run_student_mini_platform_physical.py" --platform gpu --abstract \
    --config "$R/work/runs/0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905/config.mk" \
    --parent "$R/work/planA_flat/top-parent-fault.json" \
    --expected-macros 4 --timeout 86400 --antenna-rounds 12 --fresh-drt
  say "physical rebuild finished"
}

run_bootstrap() {
  check_base_commands
  ensure_git_repo "$ORFS_DIR" https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts.git "$ORFS_COMMIT" ORFS
  ensure_git_repo "$OPENRAM_DIR" https://github.com/VLSIDA/OpenRAM.git "$OPENRAM_COMMIT" OpenRAM
  ensure_openroad
  ensure_yosys
  ensure_pdk
  ensure_vortex_toolchain
  ensure_inputs_and_views
  rebuild_physical_if_requested
  verify_final_views
  say "environment check PASS"
}

case "$MODE" in
  check|bootstrap) run_bootstrap ;;
  all)
    [ "$MODE" = "all" ] && run_bootstrap
    say "running official latency-2 reproduction chain"
    "$R/scripts/reproduce_gpu_optimization.sh" official
    ;;
  *) die "usage: $0 {check|bootstrap|all} [--install-system] [--rebuild-physical]" ;;
esac
