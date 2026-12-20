FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 gcc libc6-dev libstdc++6 ca-certificates \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /work
COPY . /work
# Default: minimal-tool CPU reproduction + GPU staged verification (works offline,
# no EDA tools). The in-tree offline GPU workspace bundle is still hash-checked.
# For the full GPU official latency-2 EDA chain from the in-tree bundle, build
# with --build-arg GPU_FULL_CHAIN=auto (and supply/provision the pinned EDA tools
# or network access + OPENROAD_DEB_URL for cleanroom bootstrap; see
# sources/experiments/gpu-p3-opt/candidate_gpu_p3/report/GPU_REPORT.md section 1.3).
ARG GPU_FULL_CHAIN=0
ENV GPU_FULL_CHAIN=${GPU_FULL_CHAIN}
RUN bash reproduce_latest.sh
