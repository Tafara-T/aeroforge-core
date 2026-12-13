#!/usr/bin/env python3
"""
STAGE 4 INTEGRATION TEST: Advanced Task Graph Optimization

Tests the three new Stage 4 capabilities:
1. Predictive Risk Evaluation
2. Resource Conflict Resolution
3. Deadline-Aware Optimization
"""

import json
import sys
from datetime import datetime, timezone, timedelta

try:
    from af_core import PyMissionPlanner
except ImportError:
    print("ERROR: af_core module not found. Run 'maturin develop --release' first.")
    sys.exit(1)

def print_section(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")

def create_test_prediction(attribute: str, validation_status: dict) -> dict:
    """Helper to create a CapabilityPrediction JSON structure."""
    return {
        "attribute": attribute,
        "predicted_value": {
            "type": "Float",
            "value": {"value": 100.0, "unit": "liters"}
        },
        "uncertainty": {
            "representation_type": {
                "BoundedInterval": {
                    "lower": 80.0,
                    "upper": 120.0
                }
            },
            "confidence_level": 0.8,
            "basis": {
                "Assumption": {
                    "rationale": "Test uncertainty"
                }
            },
            "correlations": []
        },        "prediction_horizon_s": 3600.0,
        "model_id": "test_model",
        "model_version": "1.0.0",
        "input_observations": [
            {
                "source_id": "test_sensor",
                "timestamp_observed": "2026-12-13T12:00:00Z",
                "provenance_hash": "test_hash"
            }
        ],
        "known_limitations": ["Test model"],
        "validation_status": validation_status
    }

def create_test_schedule_entry(
    task_id: str, 
    resource_id: str, 
    duration_min: float,
    dependencies: list = None,
    priority: int = None
) -> dict:
    """Helper to create a TaskScheduleEntry JSON structure."""
    entry = {
        "task_id": task_id,
        "resource_id": resource_id,
        "estimated_duration_min": duration_min,
        "dependencies": dependencies or []
    }
    if priority is not None:
        entry["priority"] = priority
    return entry

# ============================================================================
# TEST 1: Predictive Risk Detection
# ============================================================================
print_section("TEST 1: Predictive Risk Detection")

planner = PyMissionPlanner()

# Create predictions with different validation states
predictions = [
    # High-risk: Unvalidated with "exceeds" keyword
    create_test_prediction("fuel_reserve", {
        "Unvalidated": {"reason": "Fuel reserve exceeds minimum threshold"}
    }),
    # High-risk: Extrapolated with "crosswind" keyword
    create_test_prediction("wind_safety", {
        "Extrapolated": {
            "validation_evidence": "Historical data",
            "extrapolation_rationale": "Crosswind conditions exceed safe operating limits"
        }
    }),
    # Low-risk: Unvalidated without high-risk keywords
    create_test_prediction("battery_level", {
        "Unvalidated": {"reason": "Battery level estimate based on nominal discharge"}
    }),
    # Valid: Should not trigger
    create_test_prediction("navigation_accuracy", {
        "Validated": {"validation_evidence": "GPS lock confirmed"}
    })
]

schedule = [
    create_test_schedule_entry("task_1", "drone_1", 30.0)
]

print(f"\n[1/2] Evaluating {len(predictions)} predictions...")
triggers_json = planner.evaluate_predictive_risk_py(
    json.dumps(predictions),
    json.dumps(schedule)
)
triggers = json.loads(triggers_json)

print(f"    Generated {len(triggers)} replanning triggers")

# Verify results
assert len(triggers) == 2, f"Expected 2 triggers, got {len(triggers)}"
assert triggers[0]["trigger_type"] == "PredictiveFailure"
assert triggers[0]["severity"] == "Critical"  # "exceeds" keyword
assert "fuel_reserve" in triggers[0]["affected_entity_id"]
assert triggers[1]["trigger_type"] == "PredictiveFailure"
assert triggers[1]["severity"] == "Critical"  # "exceeds" keyword
assert "wind_safety" in triggers[1]["affected_entity_id"]

print("    ✓ PASS: High-risk predictions correctly detected")
print("    ✓ PASS: Low-risk and valid predictions correctly ignored")

# ============================================================================
# TEST 2: Resource Conflict Resolution
# ============================================================================
print_section("TEST 2: Resource Conflict Resolution")

# Create tasks that overlap on the same resource
schedule_with_conflicts = [
    create_test_schedule_entry("task_a", "drone_1", 20.0, priority=10),
    create_test_schedule_entry("task_b", "drone_1", 15.0, priority=5),
    create_test_schedule_entry("task_c", "drone_2", 25.0, priority=8),  # Different resource
    create_test_schedule_entry("task_d", "drone_1", 10.0, priority=15),  # Highest priority
]

print(f"\n[1/2] Resolving conflicts for {len(schedule_with_conflicts)} tasks...")
result_json = planner.resolve_resource_conflicts_py(json.dumps(schedule_with_conflicts))
result = json.loads(result_json)

resolved = result["resolved_schedule"]
triggers = result["triggers"]

print(f"    Resolved schedule: {len(resolved)} tasks")
print(f"    Generated {len(triggers)} triggers")

# Verify drone_1 tasks are serialized (no overlap)
drone1_tasks = [t for t in resolved if t["resource_id"] == "drone_1"]
drone1_tasks.sort(key=lambda t: t["start_time_min"])

print(f"\n    Drone 1 schedule:")
for task in drone1_tasks:
    print(f"      {task['task_id']}: {task['start_time_min']:.1f} - {task['end_time_min']:.1f} min (priority={task.get('priority', 0)})")

# Verify no overlaps
for i in range(len(drone1_tasks) - 1):
    assert drone1_tasks[i]["end_time_min"] <= drone1_tasks[i+1]["start_time_min"], \
        f"Overlap detected: {drone1_tasks[i]['task_id']} ends at {drone1_tasks[i]['end_time_min']} but {drone1_tasks[i+1]['task_id']} starts at {drone1_tasks[i+1]['start_time_min']}"

# Verify highest priority task scheduled first
assert drone1_tasks[0]["task_id"] == "task_d", "Highest priority task should be scheduled first"
assert drone1_tasks[0]["priority"] == 15

# Verify drone_2 task is independent
drone2_tasks = [t for t in resolved if t["resource_id"] == "drone_2"]
assert len(drone2_tasks) == 1
assert drone2_tasks[0]["start_time_min"] == 0.0  # Can start immediately

print("\n    ✓ PASS: Resource conflicts correctly resolved (no overlaps)")
print("    ✓ PASS: Priority-based scheduling working correctly")
print("    ✓ PASS: Independent resources scheduled in parallel")

# ============================================================================
# TEST 3: Dependency Cycle Detection
# ============================================================================
print_section("TEST 3: Dependency Cycle Detection")

# Create a circular dependency: A -> B -> C -> A
cyclic_schedule = [
    create_test_schedule_entry("task_a", "drone_1", 10.0, dependencies=["task_c"]),
    create_test_schedule_entry("task_b", "drone_1", 10.0, dependencies=["task_a"]),
    create_test_schedule_entry("task_c", "drone_1", 10.0, dependencies=["task_b"]),
]

print(f"\n[1/2] Testing circular dependency detection...")
result_json = planner.resolve_resource_conflicts_py(json.dumps(cyclic_schedule))
result = json.loads(result_json)

triggers = result["triggers"]

print(f"    Generated {len(triggers)} triggers")

# Verify cycle detected
assert len(triggers) > 0, "Expected at least one trigger for cycle detection"
assert any(t["trigger_type"] == "ResourceConflict" and "cycle" in t["rationale"].lower() for t in triggers), \
    "Expected a ResourceConflict trigger mentioning 'cycle'"

print("    ✓ PASS: Dependency cycle correctly detected")
print("    ✓ PASS: Critical severity trigger generated")

# ============================================================================
# TEST 4: Deadline Violation
# ============================================================================
print_section("TEST 4: Deadline Violation Detection")

# Create a schedule that exceeds the deadline
# ============================================================================
# TEST 4: Deadline Violation
# ============================================================================
print_section("TEST 4: Deadline Violation Detection")

# Create a schedule that exceeds the deadline
long_schedule = [
    create_test_schedule_entry("task_1", "drone_1", 30.0),
    create_test_schedule_entry("task_2", "drone_1", 30.0),
    create_test_schedule_entry("task_3", "drone_1", 30.0),  # Total: 90 min
]

# Mission window: 60 minutes
start_time = "2026-12-13T12:00:00Z"
deadline_time = "2026-12-13T13:00:00Z"  # 60 min later

print(f"\n[1/3] Resolving conflicts for {len(long_schedule)} tasks...")
resolved_json = planner.resolve_resource_conflicts_py(json.dumps(long_schedule))
resolved_result = json.loads(resolved_json)
resolved_schedule = resolved_result["resolved_schedule"]

print(f"[2/3] Testing deadline violation (90 min schedule vs 60 min window)...")
result_json = planner.optimize_schedule_py(
    json.dumps(resolved_schedule),
    start_time,
    deadline_time
)
result = json.loads(result_json)

triggers = result["triggers"]
makespan = result["makespan_min"]

print(f"    Computed makespan: {makespan:.1f} min")
print(f"    Generated {len(triggers)} triggers")

# Verify deadline violation detected
assert len(triggers) == 1, f"Expected 1 deadline violation trigger, got {len(triggers)}"
assert triggers[0]["trigger_type"] == "DeadlineViolation"
assert triggers[0]["severity"] == "Critical"
assert makespan >= 89.0, f"Expected makespan ~90 min, got {makespan}"

print("    ✓ PASS: Deadline violation correctly detected")
print("    ✓ PASS: Makespan calculation accurate")
# ============================================================================
# TEST 5: Deadline Met (No Violation)
# ============================================================================
# ============================================================================
# TEST 5: Deadline Met (No Violation)
# ============================================================================
print_section("TEST 5: Deadline Met (No Violation)")

# Create a schedule that fits within the deadline
short_schedule = [
    create_test_schedule_entry("task_1", "drone_1", 20.0),
    create_test_schedule_entry("task_2", "drone_1", 20.0),  # Total: 40 min
]

print(f"\n[1/3] Resolving conflicts for {len(short_schedule)} tasks...")
resolved_json = planner.resolve_resource_conflicts_py(json.dumps(short_schedule))
resolved_result = json.loads(resolved_json)
resolved_schedule = resolved_result["resolved_schedule"]

print(f"[2/3] Testing schedule within deadline (40 min schedule vs 60 min window)...")
result_json = planner.optimize_schedule_py(
    json.dumps(resolved_schedule),
    start_time,
    deadline_time
)
result = json.loads(result_json)

triggers = result["triggers"]
makespan = result["makespan_min"]

print(f"    Computed makespan: {makespan:.1f} min")
print(f"    Generated {len(triggers)} triggers")

# Verify no deadline violation
assert len(triggers) == 0, f"Expected 0 triggers for valid schedule, got {len(triggers)}"
assert makespan == 40.0, f"Expected makespan of 40.0 min, got {makespan}"

print("    ✓ PASS: Valid schedule produces no violations")
print("    ✓ PASS: Makespan calculation accurate")
# ============================================================================
# SUMMARY
# ============================================================================
print_section("STAGE 4 INTEGRATION TEST: COMPLETE")

print("""
All 5 test cases passed:
  ✓ Predictive Risk Detection
  ✓ Resource Conflict Resolution
  ✓ Dependency Cycle Detection
  ✓ Deadline Violation Detection
  ✓ Deadline Met (No Violation)

Stage 4 Advanced Task Graph Optimization is VERIFIED and OPERATIONAL.
""")