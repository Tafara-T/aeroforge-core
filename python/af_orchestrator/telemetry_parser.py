"""
STAGE 5: MAVLink Telemetry Parser

Parses .tlog files and converts MAVLink messages into Aeroforge AfStateUpdate JSON format.
"""

import json
import hashlib
from datetime import datetime, timezone
from pymavlink import mavutil

def compute_provenance_hash(msg_type: str, timestamp: float, entity_id: str, variable_name: str, value_json: str) -> str:
    """Generate a deterministic, content-derived provenance hash."""
    canonical = json.dumps({
        "msg_type": msg_type,
        "timestamp": timestamp,
        "entity_id": entity_id,
        "variable_name": variable_name,
        "value_json": value_json
    }, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode()).hexdigest()

def parse_tlog(tlog_path: str, entity_id: str = "drone_1") -> list:
    """
    Parse a MAVLink .tlog file and return a list of AfStateUpdate dictionaries.
    """
    mlog = mavutil.mavlink_connection(tlog_path)
    updates = []
    
    while True:
        msg = mlog.recv_match(blocking=False)
        if msg is None:
            break
            
        msg_type = msg.get_type()
        # pymavlink populates _timestamp for tlog files
        timestamp_us = getattr(msg, '_timestamp', 0.0)
        timestamp_obs = datetime.fromtimestamp(timestamp_us, tz=timezone.utc).isoformat().replace('+00:00', 'Z')
        timestamp_ing = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        
        if msg_type == 'SYS_STATUS':
            batt_pct = msg.battery_remaining
            if batt_pct != 255:  # 255 means unknown in MAVLink
                value = {"type": "Numerical", "value": {"magnitude": float(batt_pct), "unit": "%"}}
                value_json = json.dumps(value["value"], sort_keys=True)
                prov_hash = compute_provenance_hash(msg_type, timestamp_us, entity_id, "battery_level", value_json)
                
                updates.append({
                    "entity_id": entity_id,
                    "variable_name": "battery_level",
                    "value": value,
                    "temporal": {
                        "timestamp_observed": timestamp_obs,
                        "timestamp_ingested": timestamp_ing,
                        "validity_duration_ms": 5000,
                        "freshness_threshold_ms": 1000
                    },
                    "provenance": {
                        "source_id": "mavlink_tlog",
                        "provenance_hash": prov_hash,
                        "calibration_ref": None
                    },
                    "uncertainty": {"state": "Measured"}
                })
                
        elif msg_type == 'GPS_RAW_INT':
            lat = msg.lat / 1e7
            lon = msg.lon / 1e7
            alt = msg.alt / 1e3
            value = {"type": "Structured", "value": {"latitude": lat, "longitude": lon, "altitude": alt}}
            value_json = json.dumps(value["value"], sort_keys=True)
            prov_hash = compute_provenance_hash(msg_type, timestamp_us, entity_id, "position", value_json)
            
            updates.append({
                "entity_id": entity_id,
                "variable_name": "position",
                "value": value,
                "temporal": {
                    "timestamp_observed": timestamp_obs,
                    "timestamp_ingested": timestamp_ing,
                    "validity_duration_ms": 10000,
                    "freshness_threshold_ms": 2000
                },
                "provenance": {
                    "source_id": "mavlink_tlog",
                    "provenance_hash": prov_hash,
                    "calibration_ref": None
                },
                "uncertainty": {"state": "Measured"}
            })
            
        elif msg_type == 'ATTITUDE':
            value = {"type": "Structured", "value": {"roll": msg.roll, "pitch": msg.pitch, "yaw": msg.yaw}}
            value_json = json.dumps(value["value"], sort_keys=True)
            prov_hash = compute_provenance_hash(msg_type, timestamp_us, entity_id, "orientation", value_json)
            
            updates.append({
                "entity_id": entity_id,
                "variable_name": "orientation",
                "value": value,
                "temporal": {
                    "timestamp_observed": timestamp_obs,
                    "timestamp_ingested": timestamp_ing,
                    "validity_duration_ms": 1000,
                    "freshness_threshold_ms": 100
                },
                "provenance": {
                    "source_id": "mavlink_tlog",
                    "provenance_hash": prov_hash,
                    "calibration_ref": None
                },
                "uncertainty": {"state": "Measured"}
            })

    mlog.close()
    return updates