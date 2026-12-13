"""
STAGE 6: Model Validation Engine

Calculates prediction accuracy metrics (MAE, RMSE) by comparing sequences of 
Stage 3 predictions against Stage 5 actual telemetry outcomes.
"""

import math
from typing import List, Dict, Any

def calculate_metrics(prediction_actual_pairs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculates Mean Absolute Error (MAE) and Root Mean Square Error (RMSE).
    
    Args:
        prediction_actual_pairs: List of dicts with 'predicted' and 'actual' numeric values.
        
    Returns:
        Dictionary containing MAE, RMSE, sample_count, and validation_status.
    """
    if not prediction_actual_pairs:
        return {"validation_status": "INSUFFICIENT_DATA", "sample_count": 0}
        
    errors = []
    for pair in prediction_actual_pairs:
        pred = pair.get("predicted", 0.0)
        actual = pair.get("actual", 0.0)
        errors.append(abs(pred - actual))
        
    n = len(errors)
    mae = sum(errors) / n
    mse = sum(e**2 for e in errors) / n
    rmse = math.sqrt(mse)
    
    # Simple heuristic: if RMSE > 20% of mean actual value, flag for recalibration
    mean_actual = sum(p.get("actual", 0.0) for p in prediction_actual_pairs) / n
    threshold = mean_actual * 0.20 if mean_actual > 0 else 1.0
    
    status = "VALID" if rmse <= threshold else "RECALIBRATION_RECOMMENDED"
    
    return {
        "validation_status": status,
        "sample_count": n,
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "mean_actual": round(mean_actual, 4),
        "recalibration_threshold": round(threshold, 4)
    }