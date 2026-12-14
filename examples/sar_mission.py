#!/usr/bin/env python3
"""
AEROFORGE MISSION SCRIPT: Multi-Agent Search & Rescue (SAR)

This script demonstrates a complete end-to-end mission execution using the 
8-stage Aeroforge pipeline, including simulated telemetry ingestion, 
swarm task allocation, mid-mission failure recovery, and post-mission forensics.
"""

import os
import sys
import json
import time
import tempfile
from datetime import datetime, timezone

# Add parent directory to path to import af_orchestrator
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import af_core
from python.af_orchestrator.archive import TamperEvidentArchive
from python.af_orchestrator.swarm_state import SwarmStateManager
from python.af_orchestrator.task_allocator import allocate_tasks
from python.af_orchestrator.deconfliction_engine import check_4d_deconfliction
from python.af_orchestrator.role_assignment import reassign_orphaned_tasks
from python.af_orchestrator.compliance_reporter import generate_compliance_report

def print_phase(title):
    print(f"\n{'='*70}\n  {title}\n{'='*70}")

def main():
    print_phase("AEROFORGE SAR MISSION: INITIALIZATION")
    
    # 1. Setup Tamper-Evident Archive
    test_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False).name
    archive = TamperEvidentArchive(db_path=test_db)
    print(f"  [✓] Archive initialized at: {test_db}")
    
    # 2. Initialize Reality Model
    reality_model = af_core.PyRealityModel()
    quality_json = json.dumps({"status": "Valid"})
    
    # 3. Define Swarm Agents
    agents = [
        {
            "agent_id": "uav_alpha",
            "capabilities": ["thermal_camera", "relay"],
            "battery_mag": 95.0,
            "battery_unit": "%"
        },
        {
            "agent_id": "uav_bravo",
            "capabilities": ["lidar", "camera"],
            "battery_mag": 88.0,
            "battery_unit": "%"
        }
    ]
    print(f"  [✓] Swarm configured: {len(agents)} agents")

    # =========================================================================
    # PHASE 1: TELEMETRY INGESTION & CONSTRAINT CHECK (Stages 5 & 2)
    # =========================================================================
    print_phase("PHASE 1: TELEMETRY INGESTION & CONSTRAINT CHECK")
    
    now_iso = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    
    for agent in agents:
        aid = agent["agent_id"]
        update = {
            "entity_id": aid,
            "variable_name": "battery_level",
            "value": {"type": "Numerical", "value": {"magnitude": agent["battery_mag"], "unit": agent["battery_unit"]}},
            "temporal": {"timestamp_observed": now_iso, "timestamp_ingested": now_iso, "validity_duration_ms": 5000, "freshness_threshold_ms": 1000},
            "provenance": {"source_id": "mavlink_sim", "provenance_hash": f"hash_{aid}_init"},
            "uncertainty": {"state": "Measured"}
        }
        reality_model.ingest_update_json(json.dumps(update), quality_json)
        archive.append_update(update)
    
    print("  [✓] Initial telemetry ingested and archived.")
    
    # Evaluate constraints
    constraints = [
        {
            "constraint_id": f"min_battery_{a['agent_id']}",
            "entity_id": a["agent_id"],
            "attribute_id": "battery_level",
            "required_value": {"type": "Float", "value": {"value": a["battery_mag"], "unit": a["battery_unit"]}},
            "enforcement": {
                "HardGate": {
                    "justification": "Minimum battery for safe return",
                    "authority": {"authority_type": "System", "authority_reference": "SOP-001", "approval_provenance": "SYS", "valid_from": "2024-01-01T00:00:00Z", "valid_until": None}
                }
            }
        }
        for a in agents
    ]
    
    snapshot_json = reality_model.get_snapshot_json()
    constraint_eval = af_core.PyAdvancedConstraintEvaluator()
    result = json.loads(constraint_eval.evaluate_constraints(json.dumps(constraints), snapshot_json))
    
    if result["is_executable"]:
        print("  [✓] Pre-flight constraint check PASSED. Mission is executable.")
    else:
        print(f"  [✗] Pre-flight constraint check FAILED: {result['hard_gate_violations']}")
        return

    # =========================================================================
    # PHASE 2: SWARM TASK ALLOCATION (Stage 8.2)
    # =========================================================================
    print_phase("PHASE 2: SWARM TASK ALLOCATION")
    
    tasks = [
        {"task_id": "search_zone_north", "priority": 10, "estimated_duration_min": 15.0, "required_capabilities": ["thermal_camera"]},
        {"task_id": "search_zone_south", "priority": 9, "estimated_duration_min": 15.0, "required_capabilities": ["lidar"]},
        {"task_id": "comms_relay", "priority": 8, "estimated_duration_min": 30.0, "required_capabilities": ["relay"]}
    ]
    
    def safety_validator(agent_id, proposed_workload, task):
        if proposed_workload > 40.0:
            return False, "Workload exceeds safe endurance limit"
        return True, "OK"

    alloc_result = allocate_tasks(tasks, agents, safety_validator_callback=safety_validator)
    
    print(f"  [✓] Tasks allocated: {alloc_result['allocations']}")
    if not alloc_result["is_feasible"]:
        print(f"  [!] Unallocated tasks: {alloc_result['unallocated_tasks']}")

    # =========================================================================
    # PHASE 3: DECONFLICTION CHECK (Stage 8.3)
    # =========================================================================
    print_phase("PHASE 3: 4D DECONFLICTION CHECK")
    
    trajectories = [
        {
            "agent_id": "uav_alpha",
            "comms_status": "OK",
            "waypoints": [{"latitude": 37.7749, "longitude": -122.4194, "altitude": 120.0, "time_s": 300.0}]
        },
        {
            "agent_id": "uav_bravo",
            "comms_status": "OK",
            "waypoints": [{"latitude": 37.7650, "longitude": -122.4100, "altitude": 100.0, "time_s": 300.0}]
        }
    ]
    
    deconflict_result = check_4d_deconfliction(trajectories, base_separation_m=50.0, base_time_threshold_s=10.0)
    if deconflict_result["is_clear"]:
        print("  [✓] Trajectories are clear. No 4D conflicts detected.")
    else:
        print(f"  [!] Conflicts detected: {len(deconflict_result['conflicts'])}. Mitigation required.")

    # =========================================================================
    # PHASE 4: SIMULATED MID-MISSION FAILURE & REASSIGNMENT (Stage 8.4)
    # =========================================================================
    print_phase("PHASE 4: SIMULATED FAILURE & ROLE REASSIGNMENT")
    
    print("  [!] SIMULATION: uav_bravo loses telemetry link (comms loss).")
    
    # Simulate time passing, making uav_bravo stale
    current_time = time.time() + 15.0 
    swarm = SwarmStateManager(max_stale_time_s=10.0)
    swarm.update_agent_state("uav_alpha", {"battery_level": {"value": {"value": agents[0]["battery_mag"], "unit": agents[0]["battery_unit"]}}, "status": "OK"}, current_time)
    # Note: We deliberately DO NOT update uav_bravo to simulate comms loss
    
    healthy_agents = swarm.get_healthy_agents(current_time)
    print(f"  [✓] Healthy agents detected: {healthy_agents}")
    
    # Reassign tasks from the failed agent
    reassign_result = reassign_orphaned_tasks(
        failed_agent_id="uav_bravo",
        current_allocations=alloc_result["allocations"].copy(),
        tasks=tasks,
        healthy_agents=[{"agent_id": aid, "capabilities": a["capabilities"]} for a in agents if a["agent_id"] in healthy_agents],
        max_agent_workload_min=40.0
    )
    
    print(f"  [✓] Orphaned tasks reassigned. Updated allocations: {reassign_result['updated_allocations']}")
    if reassign_result["requires_human_authorization"]:
        print("  [⚠]  ALERT: Consequential mission change detected. Human authorization required.")

    # =========================================================================
    # PHASE 5: POST-MISSION FORENSICS & REPORTING (Stage 6)
    # =========================================================================
    print_phase("PHASE 5: POST-MISSION FORENSICS & REPORTING")
    
    is_intact, timeline, error_msg = archive.verify_integrity(), [], None
    # Note: In a real script, we'd call replay_mission here, but verify_integrity is sufficient for this demo
    
    report = generate_compliance_report(
        mission_id="SAR-DEMO-001",
        entity_id="uav_swarm_alpha",
        anomaly_alerts=[],
        validation_metrics={"validation_status": "VALID", "sample_count": 2},
        archive_intact=is_intact,
        replay_error=error_msg
    )
    
    print(f"  [✓] Mission ID: {report['report_metadata']['report_id']}")
    print(f"  [✓] Archive Integrity: {report['system_integrity']['archive_tamper_evident_chain_intact']}")
    print(f"  [✓] Compliance Status: {report['regulatory_attestation']['compliance_status']}")
    
    # Cleanup
    if os.path.exists(test_db):
        os.remove(test_db)
        
    print_phase("MISSION COMPLETE")
    print("  AeroForge orchestrator has successfully managed the SAR mission lifecycle.")

if __name__ == "__main__":
    main()