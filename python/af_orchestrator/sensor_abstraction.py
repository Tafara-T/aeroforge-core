"""
STAGE 7B-2: Sensor Abstraction Layer

Normalizes heterogeneous sensor inputs and applies uncertainty models.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

class SensorAbstractionLayer:
    """
    Normalizes raw sensor data into Aeroforge-compatible observations.
    """
    
    def __init__(self):
        self.sensor_calibrations: Dict[str, Dict[str, Any]] = {}
        self.last_readings: Dict[str, Dict[str, Any]] = {}
        self.degraded_mode: bool = False
    
    def register_sensor(self, sensor_id: str, calibration: Dict[str, Any]):
        """Registers a sensor with its calibration certificate."""
        self.sensor_calibrations[sensor_id] = calibration
    
    def ingest_raw_reading(self, sensor_id: str, raw_value: Any) -> Dict[str, Any]:
        """
        Normalizes a raw sensor reading into an Aeroforge observation.
        """
        calibration = self.sensor_calibrations.get(sensor_id, {})
        
        # Apply calibration offset/gain if available
        calibrated_value = raw_value
        if "offset" in calibration:
            calibrated_value = raw_value + calibration["offset"]
        if "gain" in calibration:
            calibrated_value = calibrated_value * calibration["gain"]
        
        # Determine uncertainty from calibration
        uncertainty = calibration.get("uncertainty", {
            "representation_type": {"BoundedInterval": {"lower": calibrated_value * 0.95, "upper": calibrated_value * 1.05}},
            "confidence_level": 0.8,
            "basis": {"Assumption": {"rationale": "Default 5% tolerance"}},
            "correlations": []
        })
        
        observation = {
            "sensor_id": sensor_id,
            "raw_value": raw_value,
            "calibrated_value": calibrated_value,
            "uncertainty": uncertainty,
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "calibration_ref": calibration.get("certificate_id"),
            "is_degraded": sensor_id not in self.sensor_calibrations
        }
        
        self.last_readings[sensor_id] = observation
        
        # Check for sensor failure
        if sensor_id not in self.sensor_calibrations:
            self.degraded_mode = True
        
        return observation
    
    def get_latest_reading(self, sensor_id: str) -> Optional[Dict[str, Any]]:
        return self.last_readings.get(sensor_id)
    
    def get_all_latest_readings(self) -> Dict[str, Dict[str, Any]]:
        return self.last_readings.copy()
    
    def is_degraded(self) -> bool:
        return self.degraded_mode