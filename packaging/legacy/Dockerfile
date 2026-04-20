# syntax=docker/dockerfile:1

# Stage 1: base with build deps
FROM python:3.12-slim AS base
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake git \
 && rm -rf /var/lib/apt/lists/*

# Stage 2: build fast_align (optional)
FROM base AS fastalign-builder
WORKDIR /build
RUN git clone https://github.com/clab/fast_align.git
WORKDIR /build/fast_align
RUN mkdir -p build && cd build && cmake .. && make

# Stage 3: app
FROM base AS app
WORKDIR /app
COPY . .
# Copy fast_align binary from builder; adjust path if needed
COPY --from=fastalign-builder /build/fast_align/build/fast_align /usr/local/bin/fast_align

# Install package + dev deps; awesome-align optional (commented)
RUN pip install --no-cache-dir -e . \
    && pip install --no-cache-dir sortedcontainers pytest pytest-cov
# To include awesome-align CPU inside the image, uncomment:
# RUN pip install --no-cache-dir awesome-align

ENV FAST_ALIGN_BIN=/usr/local/bin/fast_align

# Default shell; override CMD as needed (e.g., pytest)
CMD ["bash"]
