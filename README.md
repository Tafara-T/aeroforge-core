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