#!/usr/bin/env python3
"""
STAGE 7 INTEGRATION TEST: Real-Time Constraint Solving & HITL

Validates:
1. CSP solver finds feasible solutions
2. CSP solver detects infeasibility
3. Real-time enforcement loop runs at target frequency
4. Infeasibility resolver suggests graceful degradation
5. Sensor abstraction normalizes readings
6. Command uplink validates commands
7. Latency monitor detects degradation
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from python.af_orchestrator.csp_solver import solve_csp, Interval
from python.af_orchestrator.realtime_enforcement import RealtimeEnforcementLoop
from python.af_orchestrator.infeasibility_resolver import resolve_infeasibility
from python.af_orchestrator.sensor_abstraction import SensorAbstractionLayer
from python.af_orchestrator.command_uplink import CommandUplinkManager
from python.af_orchestrator.latency_monitor import LatencyMonitor

def print_section(title):
    print(f"\n{'='*70}\n  {title}\n{'='*70}")

def main():
    print_section("STAGE 7: REAL-TIME CSP & HITL TEST")
    
    # Test 1: CSP Solver - Feasible Case
    print("\n[1/7] Testing CSP Solver (Feasible)...")
    constraints = [
        {
            "constraint_id": "battery_min",
            "attribute_id": "battery_level",
            "required_value": {"type": "Float", "value": {"value": 80.0, "unit": "%"}},
            "enforcement": {"HardGate": {"justification": "Min battery"}}
        }
    ]
    current_state = {
        "battery_level": {"value": {"value": 85.0, "unit": "%"}}
    }
    control_vars = {"throttle": Interval(0.0, 1.0)}
    
    result = solve_csp(constraints, current_state, control_vars)
    assert result["is_feasible"] is True, f"Expected feasible, got: {result}"
    assert "throttle" in result["optimal_controls"]
    print(f"    ✓ PASS: CSP solver found feasible solution, controls: {result['optimal_controls']}")
    
    # Test 2: CSP Solver - Infeasible Case
    print("\n[2/7] Testing CSP Solver (Infeasible)...")
    infeasible_state = {
        "battery_level": {"value": {"value": 10.0, "unit": "%"}}
    }
    result_inf = solve_csp(constraints, infeasible_state, control_vars)
    assert result_inf["is_feasible"] is False
    assert "battery_min" in result_inf["infeasible_constraints"]
    print(f"    ✓ PASS: CSP solver correctly detected infeasibility: {result_inf['infeasible_constraints']}")
    
    # Test 3: Real-Time Enforcement Loop
    print("\n[3/7] Testing Real-Time Enforcement Loop...")
    call_count = [0]
    def state_provider():
        return {"battery_level": {"value": {"value": 85.0, "unit": "%"}}}
    def constraint_provider():
        return constraints
    def action_callback(result):
        call_count[0] += 1
    
    loop = RealtimeEnforcementLoop(
        frequency_hz=10.0,
        state_provider=state_provider,
        constraint_provider=constraint_provider,
        control_domains={"throttle": Interval(0.0, 1.0)},
        action_callback=action_callback
    )
    loop.start()
    time.sleep(0.5)  # Let it run for 5 iterations
    loop.stop()
    
    assert call_count[0] >= 3, f"Expected >=3 iterations, got {call_count[0]}"
    print(f"    ✓ PASS: Real-time loop executed {call_count[0]} iterations at ~10 Hz")
    
    # Test 4: Infeasibility Resolver
    print("\n[4/7] Testing Infeasibility Resolver...")
    all_constraints = [
        {
            "constraint_id": "hard_battery",
            "attribute_id": "battery_level",
            "required_value": {"type": "Float", "value": {"value": 80.0, "unit": "%"}},
            "enforcement": {"HardGate": {"justification": "Min battery"}}
        },
        {
            "constraint_id": "soft_altitude",
            "attribute_id": "altitude",
            "required_value": {"type": "Float", "value": {"value": 100.0, "unit": "m"}},
            "enforcement": {"SoftPreference": {"preference_weight": 0.7}}
        }
    ]
    
    # Hard constraint violated
    resolution = resolve_infeasibility(all_constraints, ["hard_battery"], {})
    assert resolution["resolution_strategy"] == "ABORT_MISSION"
    print(f"    ✓ PASS: Hard violation → ABORT_MISSION strategy")
    
    # Only soft preference violated
    resolution_soft = resolve_infeasibility(all_constraints, ["soft_altitude"], {})
    assert resolution_soft["resolution_strategy"] == "RELAX_SOFT"
    print(f"    ✓ PASS: Soft violation → RELAX_SOFT strategy")
    
    # Test 5: Sensor Abstraction Layer
    print("\n[5/7] Testing Sensor Abstraction Layer...")
    sal = SensorAbstractionLayer()
    sal.register_sensor("imu_01", {
        "certificate_id": "CAL-IMU-001",
        "offset": 0.5,
        "gain": 1.02,
        "uncertainty": {
            "representation_type": {"BoundedInterval": {"lower": 0.0, "upper": 0.1}},
            "confidence_level": 0.95,
            "basis": {"CalibrationCertificate": {"certificate_id": "CAL-IMU-001"}},
            "correlations": []
        }
    })
    
    reading = sal.ingest_raw_reading("imu_01", 10.0)
    expected_calibrated = (10.0 + 0.5) * 1.02
    assert abs(reading["calibrated_value"] - expected_calibrated) < 0.001
    assert reading["calibration_ref"] == "CAL-IMU-001"
    assert not sal.is_degraded()
    print(f"    ✓ PASS: Sensor calibrated: raw=10.0 → calibrated={reading['calibrated_value']:.3f}")
    
    # Test 6: Command Uplink Validation
    print("\n[6/7] Testing Command Uplink Validation...")
    # Use a dummy bridge (no real connection)
    class DummyBridge:
        def is_connected(self): return False
        connection = None
    uplink = CommandUplinkManager(DummyBridge())
    
    # Valid waypoint
    valid_cmd = {"command_id": "WP-1", "type": "WAYPOINT", "altitude_m": 50.0}
    assert uplink.validate_command(valid_cmd)["is_valid"] is True
    
    # Invalid: negative altitude
    invalid_cmd = {"command_id": "WP-2", "type": "WAYPOINT", "altitude_m": -10.0}
    validation = uplink.validate_command(invalid_cmd)
    assert validation["is_valid"] is False
    assert len(validation["violations"]) > 0
    
    # Invalid: exceeds regulatory limit
    over_limit_cmd = {"command_id": "WP-3", "type": "WAYPOINT", "altitude_m": 150.0}
    validation2 = uplink.validate_command(over_limit_cmd)
    assert validation2["is_valid"] is False
    print(f"    ✓ PASS: Command validation correctly rejects unsafe commands")
    
    # Test 7: Latency Monitor
    print("\n[7/7] Testing Latency Monitor...")
    monitor = LatencyMonitor(max_acceptable_latency_ms=50.0, window_size=10)
    
    # Simulate fast requests
    for i in range(5):
        monitor.mark_request_sent(f"req_{i}")
        time.sleep(0.01)  # 10ms latency
        monitor.mark_response_received(f"req_{i}")
    
    stats = monitor.get_stats()
    assert stats["sample_count"] == 5
    assert stats["mean_ms"] < 50.0
    assert not monitor.is_degraded()
    print(f"    ✓ PASS: Normal latency detected: mean={stats['mean_ms']:.2f}ms")
    
    # Simulate degraded requests
    for i in range(10):
        monitor.mark_request_sent(f"slow_{i}")
        time.sleep(0.1)  # 100ms latency
        monitor.mark_response_received(f"slow_{i}")
    
    assert monitor.is_degraded(), "Should detect degradation after slow requests"
    stats2 = monitor.get_stats()
    print(f"    ✓ PASS: Degradation detected: mean={stats2['mean_ms']:.2f}ms > threshold")
    
    print_section("STAGE 7: REAL-TIME CSP & HITL TEST: COMPLETE")
    print("""
All 7 Stage 7 verification points passed:
  ✓ [1] CSP solver finds feasible solutions
  ✓ [2] CSP solver detects infeasibility
  ✓ [3] Real-time enforcement loop runs at target frequency
  ✓ [4] Infeasibility resolver suggests graceful degradation
  ✓ [5] Sensor abstraction normalizes readings with calibration
  ✓ [6] Command uplink validates safety constraints
  ✓ [7] Latency monitor detects communication degradation

Stage 7 Real-Time Constraint Solving & HITL is VERIFIED and OPERATIONAL.
""")

if __name__ == "__main__":
    main()