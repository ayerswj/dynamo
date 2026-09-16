# Single image - built once and reused for BOTH the agent run and the verifier run
# (canonical TB2: no separate tests/Dockerfile). A realistic network-forensics toolbox
# (tshark, tcpdump, scapy) is provided so the agent has the obvious tools at hand; the
# difficulty is the reassembly reasoning, not tooling. Do NOT COPY solution/ or tests/
# here - Harbor overlays tests/ at /tests only at verify time, so ground truth stays out
# of the agent's reach.
#
# apt tips: don't pin apt versions (they go stale); run `apt-get update` before install;
# clean up with `rm -rf /var/lib/apt/lists/*` in the same RUN layer.
FROM public.ecr.aws/docker/library/ubuntu:24.04@sha256:0d39fcc8335d6d74d5502f6df2d30119ff4790ebbb60b364818d5112d9e3e932

ENV DEBIAN_FRONTEND=noninteractive

# System forensics tooling + python. apt versions intentionally unpinned.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip tshark tcpdump xxd \
    && rm -rf /var/lib/apt/lists/*

# Python deps. Verifier deps (pytest) + a packet library for the agent, pinned.
RUN pip install --no-cache-dir --break-system-packages \
        pytest==8.4.1 pytest-json-ctrf==0.3.5 scapy==2.5.0

# Input capture the agent analyzes (the only task data baked in - no ground truth here).
COPY data /app/data

# Pre-create the parent dir of every output path the agent writes.
RUN mkdir -p /app

WORKDIR /app
