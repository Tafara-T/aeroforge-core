# STAGE 9 ARCHITECTURE: HARDWARE & SUPPLY CHAIN PROVENANCE

## 1. Objective
Extend AeroForge's cryptographic trust model from *data* (telemetry) to *hardware*. Ensure that every physical component participating in a mission is verified, untampered, and running approved firmware before the Stage 2 Hard Gate allows mission execution.

## 2. Threat Model
- **Counterfeit Components:** Fake sensors or flight controllers with hidden backdoors.
- **Firmware Tampering:** Malicious modification of PX4/ArduPilot binaries.
- **Supply Chain Interdiction:** Hardware intercepted and modified before deployment.

## 3. Architectural Changes

### 3.1 Rust Core (`af-core`) Additions
- **New Struct: `HardwareAttestation`**
  ```rust
  pub struct HardwareAttestation {
      pub component_id: String,          // e.g., "FC_PX4_V6X_001"
      pub firmware_hash: String,         // SHA-256 of approved firmware
      pub secure_boot_signature: String, // Cryptographic signature from manufacturer
      pub verification_status: VerificationStatus, // Valid, Invalid, Unverified
  }