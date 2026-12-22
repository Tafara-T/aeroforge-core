"""
STAGE 9: Hardware Provenance Checker

Interfaces with the Rust core to verify hardware attestations against 
an approved manifest before allowing Stage 2 Hard Gates to pass.
"""

import json
from datetime import datetime, timezone
import af_core

class HardwareProvenanceChecker:
    def __init__(self, manifest_path: str):
        with open(manifest_path, 'r') as f:
            manifest_json = f.read()
        self.validator = af_core.PyProvenanceValidator(manifest_json)
    
    def verify_component(self, component_id: str, firmware_hash: str, secure_boot_signature: str) -> dict:
        """
        Verifies a single component's attestation.
        Returns: {"is_valid": bool, "status": str, "message": str}
        """
        attestation = {
            "component_id": component_id,
            "firmware_hash": firmware_hash,
            "secure_boot_signature": secure_boot_signature
        }
        
        is_valid, status, message = self.validator.verify_attestation(json.dumps(attestation))
        
        return {
            "is_valid": is_valid,
            "status": status,
            "message": message,
            "component_id": component_id
        }

    def generate_hard_gate_constraint(self, component_id: str, firmware_hash: str, secure_boot_signature: str) -> dict:
        """
        Generates a Stage 2 Hard Gate constraint based on hardware verification.
        Note: "value" must be a primitive boolean, not a nested dictionary, to match Rust StateValue::Boolean.
        """
        result = self.verify_component(component_id, firmware_hash, secure_boot_signature)
        
        return {
            "constraint_id": f"hardware_provenance_{component_id}",
            "entity_id": "system",
            "attribute_id": "hardware_trust",
            "required_value": {"type": "Boolean", "value": True},
            "enforcement": {
                "HardGate": {
                    "justification": result["message"] if not result["is_valid"] else "Hardware verified",
                    "authority": {
                        "authority_type": "System",
                        "authority_reference": "Supply-Chain-SOP-001",
                        "approval_provenance": "SECURE_BOOT",
                        "valid_from": "2024-01-01T00:00:00Z",
                        "valid_until": None
                    }
                }
            }
        }
    
    def inject_verification_into_reality_model(self, reality_model, component_id: str, firmware_hash: str, secure_boot_signature: str) -> dict:
        """
        Injects the hardware verification result into the Reality Model as a state update.
        This allows Stage 2 to look up the actual_value from the snapshot.
        """
        result = self.verify_component(component_id, firmware_hash, secure_boot_signature)
        now_iso = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        
        update = {
            "entity_id": "system",
            "variable_name": "hardware_trust",
            "value": {"type": "Boolean", "value": result["is_valid"]},
            "temporal": {
                "timestamp_observed": now_iso,
                "timestamp_ingested": now_iso,
                "validity_duration_ms": 60000,
                "freshness_threshold_ms": 10000
            },
            "provenance": {
                "source_id": "hardware_provenance_checker",
                "provenance_hash": f"hw_attest_{component_id}_{firmware_hash[:8]}"
            },
            "uncertainty": {"state": "Measured"}
        }
        
        quality_json = json.dumps({"status": "Valid"})
        reality_model.ingest_update_json(json.dumps(update), quality_json)
        
        return result
