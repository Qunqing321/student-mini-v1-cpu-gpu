FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 gcc libc6-dev libstdc++6 ca-certificates \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /work
COPY . /work
RUN bash reproduce_latest.sh
