"""
STAGE 8.4: Dynamic Role Reassignment

Detects agent degradation/failure and automatically reallocates orphaned 
tasks to remaining healthy agents, ensuring no duplicate ownership and 
flagging consequential changes for human authorization.
"""

from typing import Dict, List, Any
import time

def reassign_orphaned_tasks(
    failed_agent_id: str,
    current_allocations: Dict[str, str],
    tasks: List[Dict[str, Any]],
    healthy_agents: List[Dict[str, Any]],
    max_agent_workload_min: float = 60.0
) -> Dict[str, Any]:
    """
    Reassigns tasks from a failed agent to healthy agents.
    
    Invariant 6: Role reassignment must not create duplicate task ownership.
    Invariant 7: Every reassignment must be auditable.
    Invariant 8: Human authorization must remain available for consequential mission changes.
    """
    # Invariant 6: Explicitly remove failed agent's tasks to prevent duplicate ownership
    orphaned_task_ids = [tid for tid, aid in current_allocations.items() if aid == failed_agent_id]
    for tid in orphaned_task_ids:
        del current_allocations[tid]
    
    orphaned_tasks = [t for t in tasks if t["task_id"] in orphaned_task_ids]
    active_agents = [a for a in healthy_agents if a["agent_id"] != failed_agent_id]
    
    new_allocations = current_allocations.copy()
    permanently_unallocated = []
    successfully_reassigned = []
    requires_human_authorization = False
    audit_log = []
    
    for task in orphaned_tasks:
        assigned = False
        for agent in active_agents:
            req_caps = task.get("required_capabilities", [])
            agent_caps = agent.get("capabilities", [])
            
            if all(cap in agent_caps for cap in req_caps):
                # Check if this reassignment overloads the agent (consequential change)
                current_task_count = sum(1 for tid, aid in new_allocations.items() if aid == agent["agent_id"])
                if current_task_count >= 2:  # Threshold for consequential change
                    # NON-NEGOTIABLE: Do NOT assign. Block execution pending human authorization.
                    requires_human_authorization = True
                    permanently_unallocated.append(task["task_id"])
                    audit_log.append({
                        "timestamp": time.time(),
                        "action": "REASSIGNMENT_BLOCKED_PENDING_AUTH",
                        "task_id": task["task_id"],
                        "target_agent": agent["agent_id"],
                        "reason": "Target agent approaching workload limit; human authorization required before execution"
                    })
                    assigned = True  # Mark as "handled" (by blocking it)
                    break
                
                # Safe to assign (no overload)
                new_allocations[task["task_id"]] = agent["agent_id"]
                successfully_reassigned.append(task["task_id"])
                audit_log.append({
                    "timestamp": time.time(),
                    "action": "REASSIGNED",
                    "task_id": task["task_id"],
                    "from_agent": failed_agent_id,
                    "to_agent": agent["agent_id"]
                })
                assigned = True
                break
        
        if not assigned:
            permanently_unallocated.append(task["task_id"])
            requires_human_authorization = True  # Dropping a task is always consequential
            audit_log.append({
                "timestamp": time.time(),
                "action": "DROPPED",
                "task_id": task["task_id"],
                "reason": "No capable/available agent; requires human authorization"
            })
    
    return {
        "failed_agent": failed_agent_id,
        "orphaned_tasks_count": len(orphaned_task_ids),
        "successfully_reassigned": successfully_reassigned,
        "permanently_unallocated": permanently_unallocated,
        "updated_allocations": new_allocations,
        "requires_human_authorization": requires_human_authorization,  # Invariant 8
        "audit_log": audit_log  # Invariant 7
    }