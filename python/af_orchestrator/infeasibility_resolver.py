"""
STAGE 7A-3: Infeasibility Resolution Engine

When CSP is infeasible, identifies which constraints to relax and suggests
graceful degradation strategies.
"""

from typing import Dict, Any, List

def resolve_infeasibility(
    constraints: List[Dict[str, Any]],
    infeasible_ids: List[str],
    state_snapshot: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Analyzes infeasible constraints and suggests relaxations.
    
    Returns:
        Dict with:
          - resolution_strategy: "RELAX_SOFT" | "PRIORITIZE" | "ABORT_MISSION"
          - suggested_relaxations: List[Dict]
          - graceful_degradation: Dict
    """
    if not infeasible_ids:
        return {"resolution_strategy": "NONE_NEEDED", "suggested_relaxations": []}
    
    # Classify constraints by enforcement type
    hard_gates = []
    soft_prefs = []
    regulatory = []
    
    for c in constraints:
        cid = c.get("constraint_id")
        enforcement = c.get("enforcement", {})
        if "HardGate" in enforcement:
            hard_gates.append(c)
        elif "SoftPreference" in enforcement:
            soft_prefs.append(c)
        elif "RegulatoryGate" in enforcement:
            regulatory.append(c)
    
    infeasible_hard = [c for c in hard_gates if c.get("constraint_id") in infeasible_ids]
    infeasible_soft = [c for c in soft_prefs if c.get("constraint_id") in infeasible_ids]
    infeasible_reg = [c for c in regulatory if c.get("constraint_id") in infeasible_ids]
    
    # Decision logic
    if infeasible_hard or infeasible_reg:
        # Hard constraints violated - cannot safely proceed
        strategy = "ABORT_MISSION"
        relaxations = []
        degradation = {
            "action": "INITIATE_SAFE_LANDING",
            "reason": f"Hard constraint(s) violated: {[c.get('constraint_id') for c in infeasible_hard + infeasible_reg]}",
            "priority": "CRITICAL"
        }
    elif infeasible_soft:
        # Only soft preferences violated - can proceed with degraded performance
        strategy = "RELAX_SOFT"
        relaxations = [
            {
                "constraint_id": c.get("constraint_id"),
                "original_required": c.get("required_value"),
                "suggested_action": "RELAX_TO_TOLERANCE",
                "tolerance_factor": 1.2
            }
            for c in infeasible_soft
        ]
        degradation = {
            "action": "CONTINUE_WITH_DEGRADED_PERFORMANCE",
            "reason": f"Soft preference(s) relaxed: {[c.get('constraint_id') for c in infeasible_soft]}",
            "priority": "ADVISORY"
        }
    else:
        strategy = "PRIORITIZE"
        relaxations = []
        degradation = {"action": "REVIEW_CONSTRAINT_PRIORITY", "priority": "ADVISORY"}
    
    return {
        "resolution_strategy": strategy,
        "suggested_relaxations": relaxations,
        "graceful_degradation": degradation,
        "infeasible_hard_count": len(infeasible_hard),
        "infeasible_soft_count": len(infeasible_soft),
        "infeasible_regulatory_count": len(infeasible_reg)
    }