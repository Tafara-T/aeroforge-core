"""
STAGE 6: Anomaly Detector

Compares actual telemetry observations against Stage 3 predictions to detect
deviations beyond defined uncertainty bounds.
"""

import json
from typing import Dict, Any, List, Optional

def detect_anomaly(prediction: Dict[str, Any], actual_observation: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Checks if an actual observation falls outside the predicted uncertainty bounds.
    
    Args:
        prediction: Stage 3 prediction output (must contain 'uncertainty' and 'predicted_value')
        actual_observation: Stage 5 telemetry observation (must contain 'value')
        
    Returns:
        Anomaly alert dict if deviation detected, None otherwise.
    """
    uncertainty = prediction.get("uncertainty", {})
    rep_type = uncertainty.get("representation_type", {})
    
    # Currently supporting BoundedInterval uncertainty
    if "BoundedInterval" in rep_type:
        bounds = rep_type["BoundedInterval"]
        lower = bounds.get("lower", float('-inf'))
        upper = bounds.get("upper", float('inf'))
        
        # Extract actual value (handles both nested and flat value structures)
        actual_val = actual_observation.get("value", {})
        if isinstance(actual_val, dict) and "value" in actual_val:
            actual_val = actual_val["value"]
        if isinstance(actual_val, dict) and "magnitude" in actual_val:
            actual_val = actual_val["magnitude"]
        elif isinstance(actual_val, dict) and "value" in actual_val:
            actual_val = actual_val["value"]
            
        if not isinstance(actual_val, (int, float)):
            return {
                "severity": "UNKNOWN",
                "reason": "Actual value is not numeric, cannot evaluate bounds",
                "actual": actual_val,
                "expected_bounds": {"lower": lower, "upper": upper}
            }
            
        if actual_val < lower or actual_val > upper:
            return {
                "severity": "HIGH",
                "reason": f"Actual value {actual_val} outside predicted bounds [{lower}, {upper}]",
                "actual": actual_val,
                "expected_bounds": {"lower": lower, "upper": upper},
                "confidence_level": uncertainty.get("confidence_level", 0.0)
            }
            
    return None