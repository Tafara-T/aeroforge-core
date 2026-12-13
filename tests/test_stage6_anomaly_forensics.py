#!/usr/bin/env python3
"""
STAGE 6 INTEGRATION TEST: Anomaly Detection & Incident Forensics

Validates:
1. Anomaly detection (actual outside predicted bounds)
2. Model validation (MAE/RMSE calculation)
3. Forensic replay from TamperEvidentArchive
4. Compliance report generation
"""

import os
import sys
import json
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from python.af_orchestrator.archive import TamperEvidentArchive
from python.af_orchestrator.anomaly_detector import detect_anomaly
from python.af_orchestrator.model_validator import calculate_metrics
from python.af_orchestrator.forensic_replay import replay_mission
from python.af_orchestrator.compliance_reporter import generate_compliance_report

def print_section(title):
    print(f"\n{'='*70}\n  {title}\n{'='*70}")

def main():
    print_section("STAGE 6: ANOMALY DETECTION & FORENSICS TEST")
    
    test_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False).name
    archive = TamperEvidentArchive(db_path=test_db)
    
    try:
        # 1. Test Anomaly Detection
        print("\n[1/4] Testing Anomaly Detection...")
        prediction = {
            "attribute": "battery_level",
            "predicted_value": {"type": "Float", "value": {"value": 80.0, "unit": "%"}},
            "uncertainty": {
                "representation_type": {"BoundedInterval": {"lower": 75.0, "upper": 85.0}},
                "confidence_level": 0.9
            }
        }
        
        # Normal observation
        normal_obs = {"value": {"value": 82.0, "unit": "%"}}
        assert detect_anomaly(prediction, normal_obs) is None, "Should not detect anomaly for normal value"
        
        # Anomalous observation
        anomaly_obs = {"value": {"value": 60.0, "unit": "%"}}
        alert = detect_anomaly(prediction, anomaly_obs)
        assert alert is not None and alert["severity"] == "HIGH", "Should detect HIGH severity anomaly"
        print("    ✓ PASS: Anomaly detection correctly identifies out-of-bounds values")
        
        # 2. Test Model Validation
        print("\n[2/4] Testing Model Validation Metrics...")
        pairs = [
            {"predicted": 80.0, "actual": 82.0},
            {"predicted": 78.0, "actual": 75.0},
            {"predicted": 85.0, "actual": 84.0}
        ]
        metrics = calculate_metrics(pairs)
        assert metrics["sample_count"] == 3
        assert metrics["mae"] > 0
        assert metrics["rmse"] > 0
        assert metrics["validation_status"] in ["VALID", "RECALIBRATION_RECOMMENDED"]
        print(f"    ✓ PASS: Model validation calculated MAE={metrics['mae']}, RMSE={metrics['rmse']}")
        
        # 3. Test Forensic Replay
        print("\n[3/4] Testing Forensic Replay...")
        # Add some records to archive
        for i in range(3):
            archive.append_update({
                "entity_id": "drone_alpha_01",
                "variable_name": "battery_level",
                "value": {"value": 80.0 - (i*5), "unit": "%"},
                "temporal": {"timestamp_observed": f"2026-12-13T12:0{i}:00Z", "timestamp_ingested": f"2026-12-13T12:0{i}:01Z"},
                "provenance": {"source_id": "sim", "provenance_hash": f"hash_{i}"},
                "uncertainty": {"state": "Measured"}
            })
            
        is_intact, timeline, error_msg = replay_mission(test_db, entity_id="drone_alpha_01")
        assert is_intact is True, f"Replay should be intact: {error_msg}"
        assert len(timeline) == 3, "Timeline should contain 3 events"
        assert timeline[0]["variable_name"] == "battery_level"
        print("    ✓ PASS: Forensic replay reconstructed timeline with intact hash chain")
        
        # 4. Test Compliance Reporter
        print("\n[4/4] Testing Compliance Report Generation...")
        report = generate_compliance_report(
            mission_id="MISSION-001",
            entity_id="drone_alpha_01",
            anomaly_alerts=[alert], # Inject the anomaly we detected earlier
            validation_metrics=metrics,
            archive_intact=is_intact,
            replay_error=error_msg if not is_intact else None
        )
        
        assert report["report_metadata"]["mission_id"] == "MISSION-001"
        assert report["anomaly_summary"]["total_anomalies_detected"] == 1
        assert report["regulatory_attestation"]["compliance_status"] == "REQUIRES_REVIEW" # Due to anomaly
        print("    ✓ PASS: Compliance report generated with correct regulatory attestation")
        
    finally:
        if os.path.exists(test_db):
            os.remove(test_db)
            
    print_section("STAGE 6: ANOMALY DETECTION & FORENSICS TEST: COMPLETE")
    print("\nAll 4 Stage 6 capabilities verified and OPERATIONAL.")

if __name__ == "__main__":
    main()