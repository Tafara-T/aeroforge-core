#!/usr/bin/env python3
"""
AEROFORGE SITL HITL MISSION SCRIPT

Connects to a real PX4 SITL instance via MAVLink UDP (127.0.0.1:14540),
ingests live telemetry into the AeroForge Reality Model, evaluates 
Stage 2 Hard Gates, and authorizes arming/takeoff if safe.
"""

import os
import sys
import json
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import af_core
from pymavlink import mavutil

# Configuration
MAVLINK_ENDPOINT = "udp:127.0.0.1:14540"
AGENT_ID = "sitl_vehicle_01"
MIN_BATTERY_PERCENT = 20.0

def print_phase(title):
    print(f"\n{'='*70}\n  {title}\n{'='*70}")

def main():
    print_phase("AEROFORGE SITL HITL: INITIALIZATION")
    
    # 1. Initialize AeroForge Core
    reality_model = af_core.PyRealityModel()
    constraint_eval = af_core.PyAdvancedConstraintEvaluator()
    print("  [✓] AeroForge Rust Core initialized")

    # 2. Connect to PX4 SITL
    print(f"  [ ] Connecting to MAVLink at {MAVLINK_ENDPOINT}...")
    master = mavutil.mavlink_connection(MAVLINK_ENDPOINT)
    
    print("  [ ] Waiting for heartbeat...")
    master.wait_heartbeat(timeout=10)
    print(f"  [✓] Connected to system: {master.target_system}, component: {master.target_component}")

    # 3. Live Telemetry Ingestion & Constraint Loop
    print_phase("LIVE TELEMETRY INGESTION & CONSTRAINT CHECK")
    
    max_attempts = 50
    safe_to_arm = False
    
    for attempt in range(max_attempts):
        # Wait for a message (e.g., SYS_STATUS for battery)
        msg = master.recv_match(type=['SYS_STATUS', 'GLOBAL_POSITION_INT'], blocking=True, timeout=2.0)
        if not msg:
            continue
            
        now_iso = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        updates_to_ingest = []

        if msg.get_type() == 'SYS_STATUS':
            battery_pct = msg.battery_remaining
            updates_to_ingest.append({
                "entity_id": AGENT_ID,
                "variable_name": "battery_level",
                "value": {"type": "Numerical", "value": {"magnitude": float(battery_pct), "unit": "%"}},
                "temporal": {"timestamp_observed": now_iso, "timestamp_ingested": now_iso, "validity_duration_ms": 5000, "freshness_threshold_ms": 1000},
                "provenance": {"source_id": "px4_sitl", "provenance_hash": f"sitl_bat_{attempt}"},
                "uncertainty": {"state": "Measured"}
            })
            print(f"  [~] Ingested Battery: {battery_pct}%")

        elif msg.get_type() == 'GLOBAL_POSITION_INT':
            lat = msg.lat / 1e7
            lon = msg.lon / 1e7
            alt = msg.relative_alt / 1e3
            updates_to_ingest.append({
                "entity_id": AGENT_ID,
                "variable_name": "position",
                "value": {"type": "Structured", "value": {"latitude": lat, "longitude": lon, "altitude": alt}},
                "temporal": {"timestamp_observed": now_iso, "timestamp_ingested": now_iso, "validity_duration_ms": 10000, "freshness_threshold_ms": 2000},
                "provenance": {"source_id": "px4_sitl", "provenance_hash": f"sitl_pos_{attempt}"},
                "uncertainty": {"state": "Measured"}
            })

        # Ingest into Reality Model
        quality_json = json.dumps({"status": "Valid"})
        for update in updates_to_ingest:
            reality_model.ingest_update_json(json.dumps(update), quality_json)

        # Evaluate Stage 2 Constraints
        constraints = [
            {
                "constraint_id": "min_battery_sitl",
                "entity_id": AGENT_ID,
                "attribute_id": "battery_level",
                "required_value": {"type": "Float", "value": {"value": MIN_BATTERY_PERCENT, "unit": "%"}},
                "enforcement": {
                    "HardGate": {
                        "justification": "Minimum battery for safe SITL operation",
                        "authority": {"authority_type": "System", "authority_reference": "SITL-SOP-001", "approval_provenance": "SYS", "valid_from": "2024-01-01T00:00:00Z", "valid_until": None}
                    }
                }
            }
        ]
        
        snapshot_json = reality_model.get_snapshot_json()
        result = json.loads(constraint_eval.evaluate_constraints(json.dumps(constraints), snapshot_json))
        
        if result["is_executable"]:
            print(f"  [✓] Attempt {attempt+1}: Constraints PASSED. System is safe to arm.")
            safe_to_arm = True
            break
        else:
            print(f"  [!] Attempt {attempt+1}: Constraints VIOLATED. Waiting for valid telemetry...")
            time.sleep(0.5)

    # 4. Stage 7 HITL Action: Arm and Takeoff (if safe)
    print_phase("STAGE 7 HITL: COMMAND UPLINK AUTHORIZATION")
    
    if safe_to_arm:
        print("  [✓] NON-NEGOTIABLE SAFETY CHECK PASSED.")
        print("  [ ] Sending ARM command to PX4 SITL...")
        
        # Send ARM command via MAVLink
        master.mav.command_long_send(
            master.target_system, master.target_component,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0,
            1, 0, 0, 0, 0, 0, 0  # 1 = arm, 0 = force disarm
        )
        
        # Wait for ack
        ack = master.recv_match(type='COMMAND_ACK', blocking=True, timeout=3.0)
        if ack and ack.command == mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM:
            if ack.result == mavutil.mavlink.MAV_RESULT_ACCEPTED:
                print("  [✓] PX4 SITL ARMED SUCCESSFULLY via AeroForge HITL Bridge.")
            else:
                print(f"  [✗] PX4 rejected arm command. Result: {ack.result}")
        else:
            print("  [!] No COMMAND_ACK received from PX4.")
    else:
        print("  [✗] Mission aborted: Failed to validate safety constraints within timeout.")

    print_phase("SITL HITL MISSION COMPLETE")
    master.close()

if __name__ == "__main__":
    main()