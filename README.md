# AeroForge Core (AF)
**Aerospace Intelligence, Autonomous Systems & Engineering Innovation**  
*Governing Architecture: AF Production Blueprint v2.0*

## Overview
AeroForge Core is a high-integrity, fail-closed mission intelligence and constraint-evaluation engine designed for aerospace autonomy. It strictly separates measured reality from predictive models, enforces hard/soft constraint hierarchies, provides real-time constraint solving, and delivers defensible, auditable capability predictions with full hardware-in-the-loop (HITL) support.

## Architecture
- **Rust (`rust/af-core`)**: High-performance, memory-safe core logic (state management, uncertainty validation, predictive modeling, constraint evaluation). Exposed to Python via PyO3.
- **Python (`python/af_orchestrator`)**: Mission orchestration, external data ingestion (MAVLink), real-time CSP solving, HITL bridging, and tamper-evident SQLite archiving.
- **Schemas (`schemas/`)**: JSON-defined entity schemas loaded at runtime.

## ✅ Validated Capabilities (Stages 1–7)

### Stage 1: Reality Model Foundation
- Generic, extensible state modeling (`AfStateUpdate`, `RealityModel`).
- Policy-based uncertainty management with fail-closed safety.
- Dynamic reality snapshots with full provenance tracking.

### Stage 2: Constraint Evaluation & Modeling
- Fail-closed execution: Hard gates strictly block mission execution on missing/unreliable evidence.
- Evidence quality tracking (`Valid`, `Contradicted`, `Unknown`, `Stale`).
- High-frequency ingestion path validated (~870 steps/sec).

### Stage 3: Predictive Capability Modeling
- Production Rust implementation of `predict_fuel_endurance`, `predict_link_reliability`, and `predict_mission_duration`.
- Fail-closed design: Returns `Null` and `Unvalidated` for NaN, missing, or physically infeasible inputs (e.g., crosswind > TAS).
- DAG-based critical path scheduling with topological sort and cycle detection.

### Stage 4: Advanced Task Graph Optimization
- Predictive risk evaluation against mission schedules.
- Deterministic resource conflict resolution (serialization).
- Deadline-aware optimization with makespan verification.

### Stage 5: Real Telemetry Integration
- MAVLink `.tlog` parser converting raw bytes to `AfStateUpdate` JSON.
- Deterministic, content-derived SHA-256 provenance hashing.
- **TamperEvidentArchive**: Cryptographic hash-chain logging for operational integrity and post-mission forensics.

### Stage 6: Anomaly Detection & Incident Forensics
- Automated deviation detection comparing actual telemetry against Stage 3 prediction bounds.
- Model validation engine calculating MAE/RMSE and flagging recalibration needs.
- Forensic replay engine reconstructing timelines from the tamper-evident archive.
- Regulatory compliance reporter generating FAA/EASA-ready audit documentation.

### Stage 7: Real-Time Constraint Solving & HITL
- **CSP Solver**: Interval arithmetic for constraint propagation with threshold semantics.
- **Real-Time Enforcement Loop**: Background threading executing at configurable frequencies (validated at 10 Hz).
- **Infeasibility Resolver**: Graceful degradation strategies (ABORT_MISSION, RELAX_SOFT).
- **HITL Bridge**: Bidirectional MAVLink v2 communication (UDP/TCP/Serial) with PX4/ArduPilot.
- **Sensor Abstraction**: Calibration offset/gain application with uncertainty propagation.
- **Command Uplink**: Safety validation before uplink (e.g., altitude limits).
- **Latency Monitor**: Round-trip latency tracking with statistical analysis and degradation detection.

## 🚀 Getting Started

### Prerequisites
- Rust (1.70+)
- Python 3.10+
- `pymavlink`, `maturin`

### Setup & Build

# AeroForge Core (AF)
**Aerospace Intelligence, Autonomous Systems & Engineering Innovation**  
*Governing Architecture: AF Production Blueprint v2.0*

## Overview
AeroForge Core is a high-integrity, fail-closed mission intelligence and constraint-evaluation engine designed for aerospace autonomy. It strictly separates measured reality from predictive models, enforces hard/soft constraint hierarchies, provides real-time constraint solving, and delivers defensible, auditable capability predictions with full hardware-in-the-loop (HITL) and multi-agent swarm support.

### 🛡️ NON-NEGOTIABLE SAFETY REQUIREMENT
**Swarm-level optimization must never override individual-agent safety constraints.** A globally optimal mission is not acceptable if one aircraft violates its own safety envelope. This principle is enforced at every stage of the pipeline.

## Architecture
- **Rust (`rust/af-core`)**: High-performance, memory-safe core logic (state management, uncertainty validation, predictive modeling, constraint evaluation). Exposed to Python via PyO3.
- **Python (`python/af_orchestrator`)**: Mission orchestration, external data ingestion (MAVLink), real-time CSP solving, HITL bridging, swarm coordination, and tamper-evident SQLite archiving.
- **Schemas (`schemas/`)**: JSON-defined entity schemas loaded at runtime.

## ✅ Validated Capabilities (Stages 1–8)

### Stage 1: Reality Model Foundation
- Generic, extensible state modeling (`AfStateUpdate`, `RealityModel`).
- Policy-based uncertainty management with fail-closed safety.
- Dynamic reality snapshots with full provenance tracking.

### Stage 2: Constraint Evaluation & Modeling
- Fail-closed execution: Hard gates strictly block mission execution on missing/unreliable evidence.
- Evidence quality tracking (`Valid`, `Contradicted`, `Unknown`, `Stale`).
- High-frequency ingestion path validated (~870 steps/sec).

### Stage 3: Predictive Capability Modeling
- Production Rust implementation of `predict_fuel_endurance`, `predict_link_reliability`, and `predict_mission_duration`.
- Fail-closed design: Returns `Null` and `Unvalidated` for NaN, missing, or physically infeasible inputs.
- DAG-based critical path scheduling with topological sort and cycle detection.

### Stage 4: Advanced Task Graph Optimization
- Predictive risk evaluation against mission schedules.
- Deterministic resource conflict resolution (serialization).
- Deadline-aware optimization with makespan verification.

### Stage 5: Real Telemetry Integration
- MAVLink `.tlog` parser converting raw bytes to `AfStateUpdate` JSON.
- Deterministic, content-derived SHA-256 provenance hashing.
- **TamperEvidentArchive**: Cryptographic hash-chain logging for operational integrity and post-mission forensics.

### Stage 6: Anomaly Detection & Incident Forensics
- Automated deviation detection comparing actual telemetry against Stage 3 prediction bounds.
- Model validation engine calculating MAE/RMSE and flagging recalibration needs.
- Forensic replay engine reconstructing timelines from the tamper-evident archive.
- Regulatory compliance reporter generating FAA/EASA-ready audit documentation.

### Stage 7: Real-Time Constraint Solving & HITL
- **CSP Solver**: Interval arithmetic for constraint propagation with threshold semantics.
- **Real-Time Enforcement Loop**: Background threading executing at configurable frequencies (validated at 10 Hz).
- **Infeasibility Resolver**: Graceful degradation strategies (`ABORT_MISSION`, `RELAX_SOFT`).
- **HITL Bridge**: Bidirectional MAVLink v2 communication (UDP/TCP/Serial) with PX4/ArduPilot.
- **Sensor Abstraction**: Calibration offset/gain application with uncertainty propagation.
- **Command Uplink**: Safety validation before uplink (e.g., altitude limits).
- **Latency Monitor**: Round-trip latency tracking with statistical analysis and degradation detection.

### Stage 8: Swarm Optimization & Multi-Agent Coordination
- **Swarm State Manager**: Multi-agent state aggregation with proximity topology.
- **Task Allocator**: Constraint-aware greedy allocation with workload balancing.
- **Deconfliction Engine**: 4D trajectory intersection detection with uncertainty/latency buffers.
- **Role Reassignment**: Failure recovery with orphaned task reallocation and audit trails.
- **8 Core Invariants Enforced**: Independent validation, staleness filtering, heterogeneous capabilities, uncertainty-aware deconfliction, comms loss handling, no duplicate ownership, full audit trails, and human authorization for consequential changes.

## 🚀 Getting Started

### Prerequisites
- Rust (1.70+)
- Python 3.10+
- `pymavlink`, `maturin`

### Setup & Build
```bash
# 1. Clone and enter repository
git clone https://github.com/Tafara-T/aeroforge-core.git
cd aeroforge-core

# 2. Create and activate Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install build dependencies
pip install maturin pymavlink

# 4. Build and install the Rust extension
cd rust/af-core
maturin develop --release
cd ../..

# 5. Run the complete test suite
python3 tests/test_stage2_integration.py
python3 tests/test_stage3_predictions.py
python3 tests/test_stage4_integration.py
python3 tests/test_stage5_telemetry.py
python3 tests/test_cross_stage_e2e.py
python3 tests/test_stage6_anomaly_forensics.py
python3 tests/test_stage7_realtime_hitl.py
python3 tests/test_stage8_swarm.py
python3 tests/test_full_e2e_swarm.py