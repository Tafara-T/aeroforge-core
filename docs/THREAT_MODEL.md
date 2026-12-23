# AeroForge Threat Model

**Document Version:** 1.0  
**Date:** December 23, 2026  
**Classification:** Internal Engineering

## 1. Threat Categories

### 1.1 Data Integrity Threats
| Threat ID | Threat | Likelihood | Impact | Mitigation | Residual Risk |
|:----------|:-------|:-----------|:-------|:-----------|:--------------|
| T-01 | Telemetry spoofing (GPS, battery) | Medium | Critical | Stage 1 uncertainty bounds, Stage 5 provenance hashing | Medium — requires additional sensor fusion validation |
| T-02 | Archive tampering | Low | Critical | Stage 5 tamper-evident hash chain, thread-safe locking | Low — cryptographically verifiable |
| T-03 | NaN/Inf injection in command paths | Medium | Critical | Stage 7 math.isfinite validation | Low — validated by regression tests |

### 1.2 Availability Threats
| Threat ID | Threat | Likelihood | Impact | Mitigation | Residual Risk |
|:----------|:-------|:-----------|:-------|:-----------|:--------------|
| T-04 | Loss of datalink to agent | High | High | Stage 8.4 role reassignment, 500m exclusion zones | Medium — requires human auth for consequential changes |
| T-05 | Ground station failure | Medium | Critical | Edge-native inference (Stage 9 Extension 4, PLANNED) | High — not yet implemented |
| T-06 | Concurrent archive corruption | Low | High | Stage 5 threading.Lock | Low — validated under 10+ concurrent writers |

### 1.3 Safety Threats
| Threat ID | Threat | Likelihood | Impact | Mitigation | Residual Risk |
|:----------|:-------|:-----------|:-------|:-----------|:--------------|
| T-07 | Swarm optimization overrides individual safety | Medium | Critical | NON-NEGOTIABLE requirement enforced at every stage | Low — validated by 15-point E2E test |
| T-08 | CSP solver accepts unsafe states | Medium | Critical | Strict threshold evaluation (no tolerance) | Low — validated by regression test |
| T-09 | Takeoff to unsafe altitude | Medium | Critical | Stage 7 command validation (bounds + connection check) | Low — validated by regression test |
| T-10 | Consequential reassignment without human auth | Medium | High | Stage 8.4 blocking pending authorization | Low — validated by regression test |

### 1.4 Supply Chain Threats
| Threat ID | Threat | Likelihood | Impact | Mitigation | Residual Risk |
|:----------|:-------|:-----------|:-------|:-----------|:--------------|
| T-11 | Compromised flight controller firmware | Medium | Critical | Stage 9 hardware provenance (mock attestations) | **HIGH — real secure boot not yet integrated** |
| T-12 | Counterfeit sensors | Medium | High | Stage 9 manifest verification | **HIGH — requires hardware integration** |

### 1.5 Operational Threats
| Threat ID | Threat | Likelihood | Impact | Mitigation | Residual Risk |
|:----------|:-------|:-----------|:-------|:-----------|:--------------|
| T-13 | Non-cooperative drone incursion | High | High | C-UAS integration (Stage 9 Extension 3, PLANNED) | High — not yet implemented |
| T-14 | GPS denial/spoofing | Medium | Critical | VIO integration (Stage 9 Extension 1, PLANNED) | High — not yet implemented |
| T-15 | Regulatory non-compliance | Medium | High | Remote ID integration (Stage 9 Extension 2, PLANNED) | High — not yet implemented |

## 2. Residual Risk Summary

### Critical Residual Risks (Require Immediate Attention)
1. **T-11/T-12**: Hardware provenance uses mock attestations. Real secure boot integration required before deployment to safety-critical contexts.
2. **T-05**: No edge-native inference. Ground station failure = total loss of control.
3. **T-13/T-14/T-15**: No integration with C-UAS, VIO, or Remote ID systems.

### High Residual Risks (Require Attention Before Production)
1. **T-01**: Telemetry spoofing mitigated by uncertainty bounds but not by sensor fusion.
2. **T-04**: Datalink loss handled but requires human intervention for consequential changes.

### Medium Residual Risks (Acceptable for Non-Safety-Critical Use)
1. Large-scale swarm performance unverified.
2. Real MAVLink integration not validated against PX4.

## 3. Validation Gaps

| Gap | Current State | Required Validation | Priority |
|:----|:--------------|:--------------------|:---------|
| Real MAVLink | Script exists, not tested | PX4 SITL integration test | High |
| Hardware secure boot | Mock attestations | Real Pixhawk integration | Critical |
| Large-scale swarm | 3-10 agents tested | 100+ agent stress test | Medium |
| RAPTOR findings 1-8 | Partial coverage | Detailed specifications needed | High |

## 4. Recommended Next Steps

1. **Obtain PX4 SITL** and run `examples/sitl_hitl_mission.py` against it
2. **Request detailed specifications** for RAPTOR findings 1-8
3. **Implement Stage 9 Extension 4** (edge-native inference) to address T-05
4. **Integrate real secure boot** to address T-11/T-12
5. **Plan Stage 9 Extensions 1-3** for operational threat coverage

## 5. Approval

This threat model is a living document. It should be reviewed:
- Before any operational deployment
- After any architectural change
- Quarterly as part of safety review

---
*Prepared by: AeroForge Architecture Review Board*  
*Date: December 23, 2026*
