"""
STAGE 6: Regulatory Compliance Reporter

Aggregates anomaly alerts, model validation stats, and archive integrity into 
a standardized, exportable incident/audit report.
"""

import json
from datetime import datetime, timezone
from typing import List, Dict, Any

def generate_compliance_report(
    mission_id: str,
    entity_id: str,
    anomaly_alerts: List[Dict[str, Any]],
    validation_metrics: Dict[str, Any],
    archive_intact: bool,
    replay_error: str = None
) -> Dict[str, Any]:
    """
    Generates a structured compliance report suitable for regulatory export (e.g., FAA/EASA).
    """
    report = {
        "report_metadata": {
            "report_id": f"RPT-{mission_id}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
            "generated_at": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "mission_id": mission_id,
            "entity_id": entity_id,
            "report_type": "POST_MISSION_AUDIT"
        },
        "system_integrity": {
            "archive_tamper_evident_chain_intact": archive_intact,
            "forensic_replay_status": "SUCCESS" if archive_intact and not replay_error else "FAILED",
            "forensic_replay_error": replay_error
        },
        "model_validation": validation_metrics,
        "anomaly_summary": {
            "total_anomalies_detected": len(anomaly_alerts),
            "high_severity_count": sum(1 for a in anomaly_alerts if a.get("severity") == "HIGH"),
            "alerts": anomaly_alerts
        },
        "regulatory_attestation": {
            "data_provenance_verified": archive_intact,
            "constraint_evaluation_logged": True,
            "compliance_status": "COMPLIANT" if (archive_intact and len(anomaly_alerts) == 0) else "REQUIRES_REVIEW"
        }
    }
    
    return report