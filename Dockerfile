# ==============================================================================
# AEROFORGE CORE - PRODUCTION EDGE DEPLOYMENT
# Governing Architecture: AF Production Blueprint v2.0
# ==============================================================================

# ------------------------------------------------------------------------------
# STAGE 1: Builder (Rust + Python Build Environment)
# ------------------------------------------------------------------------------
FROM rust:1.75-slim AS builder

# Install Python build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-dev \
    python3-venv \
    python3-pip \
    build-essential \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment for maturin
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install maturin
RUN pip install --no-cache-dir maturin

# Set working directory
WORKDIR /app

# Copy the entire rust/af-core directory (Cargo.lock will be included if it exists)
# The .dockerignore file prevents copying the heavy 'target/' build directory
COPY rust/af-core/ ./rust/af-core/

# Build the Python wheel in release mode
WORKDIR /app/rust/af-core
RUN maturin build --release --out /wheels

# ------------------------------------------------------------------------------
# STAGE 2: Runtime (Minimal Python Environment)
# ------------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

# Security: Create non-root user for execution
RUN groupadd -r aeroforge && useradd -r -g aeroforge aeroforge

# Install runtime dependencies (pymavlink for HITL bridge)
# Note: libpython is already included in the python:3.11-slim base image
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy the built wheel from builder stage and install
COPY --from=builder /wheels/*.whl /wheels/
RUN pip install --no-cache-dir /wheels/*.whl

# Copy Python orchestrator code
COPY python/af_orchestrator ./python/af_orchestrator
COPY schemas ./schemas

# Install pure Python dependencies
RUN pip install --no-cache-dir pymavlink

# Security: Set ownership to non-root user and create archive directory
RUN chown -R aeroforge:aeroforge /app && \
    mkdir -p /var/lib/aeroforge/archive && \
    chown -R aeroforge:aeroforge /var/lib/aeroforge

# Switch to non-root user
USER aeroforge

# Environment variables for configuration
ENV PYTHONUNBUFFERED=1
ENV ARCHIVE_PATH=/var/lib/aeroforge/archive/aeroforge.db
ENV MAVLINK_PORT=14540
ENV LOG_LEVEL=INFO

# Expose MAVLink UDP port for HITL telemetry
EXPOSE 14540/udp

# Default command (can be overridden by docker-compose or k8s)
# Example: python3 -m python.af_orchestrator.main --mode swarm
CMD ["python3", "-c", "import af_core; print('AeroForge Core initialized successfully. Ready for mission orchestration.')"]