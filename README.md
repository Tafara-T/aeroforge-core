# AeroForge Core

**Aerospace systems engineering prototype for telemetry-informed mission constraints, evidence provenance, and multi-agent coordination.**

AeroForge Core explores a safety-oriented architecture that combines a Rust computational core with Python orchestration. Its design emphasizes explicit evidence quality, constraint evaluation, bounded prediction, mission-state handling, and human oversight.

> **Project status:** Engineering prototype. This repository does not establish certification, operational flight readiness, production deployment, or validation on real aircraft. Simulated and test-harness results must not be interpreted as flight-test evidence.

## What the repository contains

- **Rust core** in `rust/af-core`: state and prediction logic exposed to Python through PyO3.
- **Python orchestration** in `python/af_orchestrator`: telemetry ingestion, constraint-solving, enforcement-loop, swarm coordination, and evidence archive components.
- **Schemas** in `schemas/`: structured data definitions used by the project.
- **Examples and tests** in `examples/` and `tests/`: demonstrations and test harnesses for the staged capabilities.

## Implemented areas represented in source

| Area | Source evidence | Scope and qualification |
|---|---|---|
| State and evidence modelling | `rust/af-core`, `python/af_orchestrator` | State updates, provenance fields and evidence-quality handling. |
| Predictive calculations | `rust/af-core/src/prediction.rs` | Fuel-endurance, link-reliability and mission-duration prediction functions. Model validity depends on input assumptions and test coverage. |
| Constraint evaluation | `python/af_orchestrator/csp_solver.py` | Constraint-solving components and hard/soft constraint handling. |
| Telemetry ingestion | `python/af_orchestrator` | MAVLink-related parsing and conversion code exists. This is not evidence of successful aircraft integration. |
| Evidence archive | `python/af_orchestrator/archive.py` | SQLite-backed archive with hash-chain functionality. A hash chain alone does not establish tamper-proof or regulatory-grade storage. |
| Real-time orchestration | `python/af_orchestrator/realtime_enforcement.py` | Configurable enforcement-loop implementation. Timing and determinism require target-hardware measurement. |
| Multi-agent coordination | `python/af_orchestrator/swarm_state.py` and related modules | Swarm state, allocation, deconfliction and reassignment components. Scale and safety claims require broader independent validation. |

## Validation boundaries

The repository includes unit, integration, regression and simulated end-to-end test scripts. Those are useful engineering evidence, but a test file existing in a repository is not proof that it passed in a clean environment.

The following boundaries are explicit:

- **PX4 SITL / real aircraft:** The repository's own limitation notes state that the HITL mission example has not been validated against real PX4 SITL or physical hardware.
- **Hardware secure boot:** Real hardware attestation is not implemented; mock attestation must be treated as simulation only.
- **Large swarms:** Existing test scenarios use small agent counts. Behaviour at 100+ agents is unverified.
- **Performance figures:** Throughput and timing numbers require reproducible benchmark scripts, environment details, repeated runs and recorded outputs before being presented as benchmark claims.
- **Safety and certification:** No FAA/EASA certification, flight approval, or operational safety case is claimed.
- **Independent assurance:** The repository does not by itself establish independent verification of all safety invariants or threat mitigations.

## Build and test

Prerequisites listed by the project:

- Rust toolchain
- Python 3.10+
- `maturin`
- `pymavlink`

Example setup:

```bash
git clone https://github.com/Tafara-T/aeroforge-core.git
cd aeroforge-core

python3 -m venv .venv
source .venv/bin/activate
pip install maturin pymavlink

cd rust/af-core
maturin develop --release
cd ../..
```

The repository contains test scripts including:

```bash
python3 tests/test_stage2_integration.py
python3 tests/test_stage3_predictions.py
python3 tests/test_stage4_integration.py
python3 tests/test_stage5_telemetry.py
python3 tests/test_cross_stage_e2e.py
python3 tests/test_stage6_anomaly_forensics.py
python3 tests/test_stage7_realtime_hitl.py
python3 tests/test_stage8_swarm.py
python3 tests/test_full_e2e_swarm.py
python3 tests/test_production_readiness.py
```

Run them in a clean environment and retain the actual command output, dependency versions, platform details and commit SHA when publishing validation results. Some test scripts use simulated or dummy interfaces; identify those separately from real integration tests.

## Roadmap, not current capability

Potential future work includes GPS-denied state estimation, Remote ID / UTM integration, non-cooperative traffic detection, edge deployment, and hardware supply-chain attestation. These are roadmap concepts and must not be presented as implemented features.

## Engineering principles

- Preserve the distinction between measured telemetry, derived estimates and predictions.
- Treat missing, stale, contradictory or physically invalid evidence explicitly.
- Keep hard safety constraints separate from optimization objectives.
- Do not let swarm-level optimization override an individual agent's safety envelope.
- Require human authorization for consequential operations.
- Make validation claims traceable to reproducible evidence.

## Author's focus

AeroForge Core is an independent systems-engineering project demonstrating work across Rust/Python integration, telemetry processing, constraint-oriented software, provenance, and multi-agent orchestration. The public repository is intended as a technical portfolio and learning artifact, not a product sale or a claim of flight-certified autonomy.
