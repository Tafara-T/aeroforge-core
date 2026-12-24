//! Stage 9: Hardware & Supply Chain Provenance Validator
//! Ensures that physical components participating in a mission are verified, 
//! untampered, and running approved firmware before mission execution.

use pyo3::prelude::*;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub enum VerificationStatus {
    Valid,
    Invalid,
    Unverified,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HardwareAttestation {
    pub component_id: String,
    pub firmware_hash: String,
    pub secure_boot_signature: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ApprovedComponent {
    pub component_id: String,
    pub allowed_firmware_hashes: Vec<String>,
    pub manufacturer_signature: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HardwareManifest {
    pub approved_components: Vec<ApprovedComponent>,
}

#[pyclass]
pub struct PyProvenanceValidator {
    manifest: HardwareManifest,
}

#[pymethods]
impl PyProvenanceValidator {
    #[new]
    pub fn new(manifest_json: &str) -> PyResult<Self> {
        let manifest: HardwareManifest = serde_json::from_str(manifest_json)
            .map_err(|e| pyo3::exceptions::PyValueError::new_err(format!("Invalid manifest JSON: {}", e)))?;
        Ok(Self { manifest })
    }

    /// Verifies a hardware attestation against the loaded manifest.
    /// Returns a tuple: (is_valid: bool, status: str, error_message: str)
    pub fn verify_attestation(&self, attestation_json: &str) -> PyResult<(bool, String, String)> {
        let attestation: HardwareAttestation = serde_json::from_str(attestation_json)
            .map_err(|e| pyo3::exceptions::PyValueError::new_err(format!("Invalid attestation JSON: {}", e)))?;

        // Find the component in the manifest
        let approved = self.manifest.approved_components.iter().find(|c| c.component_id == attestation.component_id);

        match approved {
            Some(approved_comp) => {
                // Check firmware hash
                if !approved_comp.allowed_firmware_hashes.contains(&attestation.firmware_hash) {
                    return Ok((
                        false,
                        "Invalid".to_string(),
                        format!("Firmware hash mismatch for component {}", attestation.component_id),
                    ));
                }

                // WARNING: DEMO PLACEHOLDER ONLY
                // NON-NEGOTIABLE FOR PRODUCTION: This must be replaced with actual cryptographic
                // signature verification (e.g., ECDSA/RSA via `ring` or `openssl` crate).
                // String equality does NOT establish authenticity of hardware attestation.
                // See docs/THREAT_MODEL.md (Threat T-13/T-14) for residual risk details.
                if approved_comp.manufacturer_signature != attestation.secure_boot_signature {
                    return Ok((
                        false,
                        "Invalid".to_string(),
                        format!("Secure boot signature mismatch for component {}", attestation.component_id),
                    ));
                }

                Ok((true, "Valid".to_string(), "Hardware attestation verified successfully".to_string()))
            }
            None => Ok((
                false,
                "Unverified".to_string(),
                format!("Component {} not found in approved manifest", attestation.component_id),
            )),
        }
    }
}