#!/usr/bin/env python3
"""
STAGE 9 INTEGRATION TEST: Hardware & Supply Chain Provenance

Validates that unverified or tampered hardware components correctly 
trigger Hard Gate failures, blocking mission execution.
"""

import os
import sys
import json
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import af_core
from python.af_orchestrator.hardware_provenance_checker import HardwareProvenanceChecker

def print_section(title):
    print(f"\n{'='*70}\n  {title}\n{'='*70}")

def main():
    print_section("STAGE 9: HARDWARE PROVENANCE TEST")
    
    # 1. Create a temporary approved manifest
    manifest_data = {
        "approved_components": [
            {
                "component_id": "FC_PX4_V6X_001",
                "allowed_firmware_hashes": ["a1b2c3d4e5f6", "valid_hash_123"],
                "manufacturer_signature": "SIG_MANUFACTURER_TRUSTED"
            }
        ]
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(manifest_data, f)
        manifest_path = f.name
    
    try:
        checker = HardwareProvenanceChecker(manifest_path)
        print("  [✓] Provenance checker initialized with approved manifest")
        
        # Test 1: Valid Hardware
        print("\n[1/3] Testing Valid Hardware Attestation...")
        valid_result = checker.verify_component(
            component_id="FC_PX4_V6X_001",
            firmware_hash="valid_hash_123",
            secure_boot_signature="SIG_MANUFACTURER_TRUSTED"
        )
        assert valid_result["is_valid"] is True
        assert valid_result["status"] == "Valid"
        print("    ✓ PASS: Valid hardware accepted")
        
        # Test 2: Tampered Firmware Hash
        print("\n[2/3] Testing Tampered Firmware Hash...")
        tampered_result = checker.verify_component(
            component_id="FC_PX4_V6X_001",
            firmware_hash="malicious_hash_999",
            secure_boot_signature="SIG_MANUFACTURER_TRUSTED"
        )
        assert tampered_result["is_valid"] is False
        assert tampered_result["status"] == "Invalid"
        print("    ✓ PASS: Tampered firmware correctly rejected")
        
        # Test 3: Unverified Component (Not in manifest)
        print("\n[3/3] Testing Unverified Component...")
        unknown_result = checker.verify_component(
            component_id="UNKNOWN_CAMERA_001",
            firmware_hash="any_hash",
            secure_boot_signature="any_sig"
        )
        assert unknown_result["is_valid"] is False
        assert unknown_result["status"] == "Unverified"
        print("    ✓ PASS: Unverified component correctly rejected")
        
        # Test 4: Integration with Stage 2 Constraint Evaluator (Hard Gate)
        print("\n[4/4] Testing Stage 2 Hard Gate Integration...")
        
        # Create reality model and inject hardware verification result
        reality_model = af_core.PyRealityModel()
        
        # Inject tampered hardware attestation into reality model
        verification_result = checker.inject_verification_into_reality_model(
            reality_model=reality_model,
            component_id="FC_PX4_V6X_001",
            firmware_hash="malicious_hash_999",
            secure_boot_signature="SIG_MANUFACTURER_TRUSTED"
        )
        
        print(f"    [DEBUG] Verification result: {verification_result}")
        
        # Verify the injection returned the expected result
        assert verification_result["is_valid"] is False
        assert verification_result["status"] == "Invalid"
        
        # Generate constraint (without actual_value)
        constraint = checker.generate_hard_gate_constraint(
            component_id="FC_PX4_V6X_001",
            firmware_hash="malicious_hash_999",
            secure_boot_signature="SIG_MANUFACTURER_TRUSTED"
        )
        
        print(f"    [DEBUG] Generated constraint: {json.dumps(constraint, indent=2)}")
        
        # Get snapshot (now includes hardware_trust = False)
        snapshot_json = reality_model.get_snapshot_json()
        snapshot = json.loads(snapshot_json)
        print(f"    [DEBUG] Reality Model snapshot keys: {list(snapshot.keys())}")
        if "system" in snapshot:
            print(f"    [DEBUG] System state: {snapshot['system']}")
        
        # Evaluate constraints
        constraint_eval = af_core.PyAdvancedConstraintEvaluator()
        eval_result = json.loads(constraint_eval.evaluate_constraints(json.dumps([constraint]), snapshot_json))
        
        print(f"    [DEBUG] Evaluation result: {json.dumps(eval_result, indent=2)}")
        
        assert eval_result["is_executable"] is False, "Mission should be aborted due to hardware failure"
        assert len(eval_result["hard_gate_violations"]) > 0, "Expected at least one hard gate violation"
        
        print("    ✓ PASS: Stage 2 Hard Gate correctly aborted mission due to hardware failure")
        
    finally:
        if os.path.exists(manifest_path):
            os.remove(manifest_path)
            
    print_section("STAGE 9: HARDWARE PROVENANCE TEST: COMPLETE")
    print("""
All Stage 9 verification points passed:
  ✓ Valid hardware attestation accepted
  ✓ Tampered firmware hash rejected
  ✓ Unverified component rejected
  ✓ Stage 2 Hard Gate integration blocks execution on hardware failure

NON-NEGOTIABLE: Mission aborted if hardware supply chain trust is broken.
Stage 9 Hardware Provenance is VERIFIED and OPERATIONAL.
""")

if __name__ == "__main__":
    main()