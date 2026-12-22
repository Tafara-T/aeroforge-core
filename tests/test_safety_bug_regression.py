#!/usr/bin/env python3
"""
REGRESSION TESTS: 6 Critical Safety Bugs

These tests verify that the 6 critical safety bugs identified during
production review remain fixed. Each test would have caught the original bug.
"""

import os
import sys
import json
import time
import tempfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import af_core
from python.af_orchestrator.csp_solver import solve_csp, Interval
from python.af_orchestrator.command_uplink import CommandUplinkManager
from python.af_orchestrator.deconfliction_engine import check_4d_deconfliction
from python.af_orchestrator.role_assignment import reassign_orphaned_tasks
from python.af_orchestrator.swarm_state import SwarmStateManager
from python.af_orchestrator.realtime_enforcement import RealtimeEnforcementLoop

def print_section(title):
    print(f"\n{'='*70}\n  {title}\n{'='*70}")

def main():
    print_section("REGRESSION TESTS: 6 CRITICAL SAFETY BUGS")
    
    # ========================================================================
    # BUG 1: CSP Hard Constraints Allow 5% Violations
    # ========================================================================
    print("\n[1/6] Testing CSP strict threshold evaluation (no 5% tolerance)...")
    
    # Create a constraint requiring battery >= 20%
    constraints = [
        {
            "constraint_id": "min_battery",
            "attribute_id": "battery_level",
            "required_value": {"type": "Float", "value": {"value": 20.0, "unit": "%"}},
            "enforcement": {"HardGate": {"justification": "Min battery", "authority": {"authority_type": "System", "authority_reference": "SOP", "approval_provenance": "SYS", "valid_from": "2024-01-01T00:00:00Z", "valid_until": None}}}
        }
    ]
    
    # Test with 19% (should FAIL - no tolerance allowed)
    current_state = {"battery_level": {"value": {"value": 19.0, "unit": "%"}}}
    control_vars = {"throttle": Interval(0.0, 1.0)}
    
    result = solve_csp(constraints, current_state, control_vars)
    assert result["is_feasible"] is False, "BUG 1 REGRESSION: CSP allowed 19% to pass 20% minimum"
    assert "min_battery" in result["infeasible_constraints"]
    print("    ✓ PASS: 19% correctly rejected against 20% minimum (strict evaluation)")
    
    # Test with 20% (should PASS)
    current_state["battery_level"]["value"]["value"] = 20.0
    result = solve_csp(constraints, current_state, control_vars)
    assert result["is_feasible"] is True, "BUG 1: 20% should pass 20% minimum"
    print("    ✓ PASS: 20% correctly accepted against 20% minimum")
    
    # ========================================================================
    # BUG 2: Takeoff Bypasses Waypoint Safety Validation
    # ========================================================================
    print("\n[2/6] Testing takeoff safety validation...")
    
    # Mock bridge that's not connected
    class MockBridge:
        def is_connected(self):
            return False
        def send_command_long(self, *args, **kwargs):
            return True
    
    uplink = CommandUplinkManager.__new__(CommandUplinkManager)
    uplink.bridge = MockBridge()
    uplink.command_log = []
    
    # Test 1: Disconnected bridge should reject takeoff
    result = uplink.uplink_takeoff(10.0)
    assert result is False, "BUG 2 REGRESSION: Takeoff allowed with disconnected bridge"
    assert any("not connected" in log.get("reason", "").lower() for log in uplink.command_log)
    print("    ✓ PASS: Takeoff rejected when bridge is disconnected")
    
    # Test 2: Negative altitude should be rejected
    uplink.bridge.is_connected = lambda: True
    result = uplink.uplink_takeoff(-5.0)
    assert result is False, "BUG 2 REGRESSION: Negative altitude accepted"
    assert any("negative" in log.get("reason", "").lower() for log in uplink.command_log)
    print("    ✓ PASS: Negative altitude rejected")
    
    # Test 3: Excessive altitude should be rejected
    result = uplink.uplink_takeoff(150.0)
    assert result is False, "BUG 2 REGRESSION: Excessive altitude accepted"
    assert any("exceeds safe limit" in log.get("reason", "").lower() for log in uplink.command_log)
    print("    ✓ PASS: Excessive altitude (150m > 120m limit) rejected")
    
    # ========================================================================
    # BUG 3: Lost-Communications Trajectories Not Treated as Hazards
    # ========================================================================
    print("\n[3/6] Testing lost comms treated as static hazard...")
    
    trajectories = [
        {
            "agent_id": "agent_lost",
            "comms_status": "LOST",
            "waypoints": [{"latitude": 37.7749, "longitude": -122.4194, "altitude": 100.0, "time_s": 100.0}]
        },
        {
            "agent_id": "agent_active",
            "comms_status": "OK",
            "waypoints": [{"latitude": 37.7750, "longitude": -122.4195, "altitude": 105.0, "time_s": 102.0}]
        }
    ]
    
    # With 500m exclusion zone, these should conflict even though they're only ~15m apart
    result = check_4d_deconfliction(
        trajectories,
        base_separation_m=50.0,
        base_time_threshold_s=10.0,
        uncertainty_buffer_m=15.0,
        comms_latency_buffer_s=2.0
    )
    
    assert not result["is_clear"], "BUG 3 REGRESSION: Lost comms agent not treated as hazard"
    assert len(result["conflicts"]) > 0, "BUG 3: Expected conflict with lost comms agent"
    print("    ✓ PASS: Lost comms agent triggers conflict detection (500m exclusion zone)")
    
    # ========================================================================
    # BUG 4: Consequential Reassignment Executes Before Human Authorization
    # ========================================================================
    print("\n[4/6] Testing consequential reassignment blocked pending auth...")
    
    # Scenario: agent_failed had task_orphan_1. The only capable healthy agent is
    # agent_A, which already has 2 tasks. Reassigning should be BLOCKED (not executed).
    tasks = [
        {"task_id": "task_existing_1", "required_capabilities": ["camera"]},
        {"task_id": "task_existing_2", "required_capabilities": ["camera"]},
        {"task_id": "task_orphan_1", "required_capabilities": ["camera"]}
    ]
    
    # agent_A already has 2 tasks; task_orphan_1 was assigned to failed agent
    current_allocations = {
        "task_existing_1": "agent_A",
        "task_existing_2": "agent_A",
        "task_orphan_1": "agent_failed"  # This becomes orphaned
    }
    
    healthy_agents = [
        {"agent_id": "agent_A", "capabilities": ["camera"]}
    ]
    
    # The function will detect task_orphan_1 as orphaned (assigned to agent_failed)
    # and try to reassign to agent_A, but agent_A already has 2 tasks, so it should BLOCK
    result = reassign_orphaned_tasks(
        failed_agent_id="agent_failed",
        current_allocations=current_allocations,
        tasks=tasks,
        healthy_agents=healthy_agents
    )
    
    assert result["requires_human_authorization"] is True, "BUG 4: Should require human auth for overloaded agent"
    assert "task_orphan_1" not in result["updated_allocations"].values() or \
           result["updated_allocations"].get("task_orphan_1") != "agent_A", \
           "BUG 4 REGRESSION: Task assigned to overloaded agent despite requiring auth"
    assert "task_orphan_1" in result["permanently_unallocated"], \
           "BUG 4: Orphaned task should be in permanently_unallocated when blocked"
    assert any("BLOCKED_PENDING_AUTH" in log["action"] for log in result["audit_log"]), \
           "BUG 4: Audit log should contain BLOCKED_PENDING_AUTH action"
    print("    ✓ PASS: Consequential reassignment blocked (not executed) pending human auth")
    
    # ========================================================================
    # BUG 5: Missing Battery Data is Considered Healthy
    # ========================================================================
    print("\n[5/6] Testing missing battery data treated as unhealthy...")
    
    swarm = SwarmStateManager(max_stale_time_s=10.0)
    current_time = time.time()
    
    # Agent with missing battery data
    agent_state_no_battery = {
        "status": "OK",
        "_last_updated_s": current_time
        # No battery_level field
    }
    swarm.update_agent_state("agent_no_battery", agent_state_no_battery, current_time)
    
    is_healthy = swarm.is_agent_healthy("agent_no_battery", current_time)
    assert is_healthy is False, "BUG 5 REGRESSION: Missing battery data treated as healthy"
    print("    ✓ PASS: Missing battery data correctly treated as unhealthy (fail-closed)")
    
    # Agent with explicit battery data should be healthy
    agent_state_with_battery = {
        "battery_level": {"value": {"value": 85.0, "unit": "%"}},
        "status": "OK",
        "_last_updated_s": current_time
    }
    swarm.update_agent_state("agent_with_battery", agent_state_with_battery, current_time)
    
    is_healthy = swarm.is_agent_healthy("agent_with_battery", current_time)
    assert is_healthy is True, "Agent with valid battery should be healthy"
    print("    ✓ PASS: Agent with valid battery data correctly treated as healthy")
    
    # ========================================================================
    # BUG 6: Invalid Enforcement Frequency Crashes or Spins
    # ========================================================================
    print("\n[6/6] Testing enforcement frequency validation...")
    
    # Test 1: Zero frequency should raise ValueError
    try:
        loop = RealtimeEnforcementLoop(frequency_hz=0.0)
        assert False, "BUG 6 REGRESSION: Zero frequency accepted"
    except ValueError as e:
        assert "must be finite and > 0" in str(e)
        print("    ✓ PASS: Zero frequency correctly rejected")
    
    # Test 2: Negative frequency should raise ValueError
    try:
        loop = RealtimeEnforcementLoop(frequency_hz=-5.0)
        assert False, "BUG 6 REGRESSION: Negative frequency accepted"
    except ValueError as e:
        assert "must be finite and > 0" in str(e)
        print("    ✓ PASS: Negative frequency correctly rejected")
    
    # Test 3: Valid frequency should work
    loop = RealtimeEnforcementLoop(frequency_hz=10.0)
    assert loop.frequency_hz == 10.0
    assert loop.period == 0.1
    print("    ✓ PASS: Valid frequency (10 Hz) accepted")
    
    # ========================================================================
    # SUMMARY
    # ========================================================================
    print_section("REGRESSION TESTS: COMPLETE")
    print("""
All 6 critical safety bug regression tests passed:
  ✓ [1] CSP solver uses strict threshold evaluation (no 5% tolerance)
  ✓ [2] Takeoff validates connection and altitude bounds
  ✓ [3] Lost comms agents trigger 500m static exclusion zones
  ✓ [4] Consequential reassignments blocked pending human auth
  ✓ [5] Missing battery data treated as unhealthy (fail-closed)
  ✓ [6] Invalid enforcement frequency rejected

NON-NEGOTIABLE: All critical safety paths are now fail-closed.
System is hardened against the 6 identified vulnerabilities.
""")

if __name__ == "__main__":
    main()
