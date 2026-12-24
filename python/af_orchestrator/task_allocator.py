import math
"""
STAGE 8.2: Multi-Agent Task Allocator

Solves the Multi-Agent Task Allocation Problem (MTAP) using constraint-aware
greedy allocation. Strictly respects heterogeneous capabilities and maintains
a full audit trail.
"""

from typing import Dict, List, Any
import time

def allocate_tasks(
    tasks: List[Dict[str, Any]],
    agents: List[Dict[str, Any]],
    safety_validator_callback: callable = None
) -> Dict[str, Any]:
    """
    Allocates tasks to agents based on capabilities, workload, and safety.
    
    Invariant 3: Task allocation must respect heterogeneous capabilities.
    Invariant 7: Every allocation must be auditable.
    Non-negotiable: Swarm optimization never overrides individual safety.
    """
    allocations = {}
    unallocated = []
    agent_workload = {a["agent_id"]: 0.0 for a in agents}
    agent_capabilities = {a["agent_id"]: a.get("capabilities", []) for a in agents}
    audit_log = []
    
    # Sort tasks by priority (descending)
    sorted_tasks = sorted(tasks, key=lambda x: x.get("priority", 0), reverse=True)
    
    for task in sorted_tasks:
        task_id = task["task_id"]
        required_caps = task.get("required_capabilities", [])
        duration = task.get("estimated_duration_min", 10.0)
        
        # NON-NEGOTIABLE: Validate duration to prevent workload corruption
        if not math.isfinite(duration) or duration <= 0.0:
            audit_log.append({
                "timestamp": time.time(),
                "action": "REJECT_TASK",
                "task_id": task_id,
                "reason": f"Invalid task duration: {duration} (must be finite and > 0)"
            })
            continue
        
        best_agent = None
        min_workload = float('inf')
        rejection_reason = "No capable agent available"
        
        for agent in agents:
            aid = agent["agent_id"]
            
            # Invariant 3: Fail-closed capability check
            if not all(cap in agent_capabilities[aid] for cap in required_caps):
                continue
            
            # Non-negotiable: Verify individual safety envelope before allocation
            if safety_validator_callback:
                proposed_workload = agent_workload[aid] + duration
                is_safe, reason = safety_validator_callback(aid, proposed_workload, task)
                if not is_safe:
                    rejection_reason = f"Safety envelope violation for {aid}: {reason}"
                    continue
            
            # Workload balancing
            if agent_workload[aid] < min_workload:
                min_workload = agent_workload[aid]
                best_agent = aid
        
        if best_agent:
            allocations[task_id] = best_agent
            agent_workload[best_agent] += duration
            audit_log.append({
                "timestamp": time.time(),
                "action": "ALLOCATE",
                "task_id": task_id,
                "agent_id": best_agent,
                "reason": "Capabilities matched, safety validated, lowest workload"
            })
        else:
            unallocated.append(task_id)
            audit_log.append({
                "timestamp": time.time(),
                "action": "REJECT",
                "task_id": task_id,
                "reason": rejection_reason
            })
    
    return {
        "is_feasible": len(unallocated) == 0,
        "allocations": allocations,
        "unallocated_tasks": unallocated,
        "agent_workloads": agent_workload,
        "audit_log": audit_log  # Invariant 7
    }