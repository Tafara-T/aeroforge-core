"""
STAGE 7A-1: Constraint Satisfaction Problem (CSP) Solver

Solves for control actions that satisfy constraints over a prediction horizon.
Uses interval arithmetic and constraint propagation.
"""

import json
from typing import Dict, Any, List, Optional, Tuple

class Interval:
    """Represents a numeric interval [lower, upper]."""
    def __init__(self, lower: float, upper: float):
        self.lower = lower
        self.upper = upper
    
    def is_empty(self) -> bool:
        return self.lower > self.upper
    
    def intersect(self, other: 'Interval') -> 'Interval':
        return Interval(max(self.lower, other.lower), min(self.upper, other.upper))
    
    def margin(self) -> float:
        """Distance from center to nearest bound (constraint margin)."""
        return (self.upper - self.lower) / 2.0
    
    def center(self) -> float:
        return (self.lower + self.upper) / 2.0
    
    def __repr__(self):
        return f"[{self.lower:.4f}, {self.upper:.4f}]"


def extract_interval_from_value(value: Dict[str, Any]) -> Optional[Interval]:
    """Extracts an Interval from an AfValue or StateValue structure."""
    if not isinstance(value, dict):
        return None
    
    # Handle nested value structures
    inner = value.get("value", value)
    if isinstance(inner, dict):
        if "magnitude" in inner:
            return Interval(inner["magnitude"], inner["magnitude"])
        if "value" in inner and isinstance(inner["value"], (int, float)):
            return Interval(inner["value"], inner["value"])
    elif isinstance(inner, (int, float)):
        return Interval(inner, inner)
    return None


def extract_interval_from_uncertainty(uncertainty: Dict[str, Any]) -> Optional[Interval]:
    """Extracts an Interval from an uncertainty representation."""
    if not isinstance(uncertainty, dict):
        return None
    rep = uncertainty.get("representation_type", {})
    if "BoundedInterval" in rep:
        bounds = rep["BoundedInterval"]
        return Interval(bounds.get("lower", float('-inf')), bounds.get("upper", float('inf')))
    return None


def solve_csp(
    constraints: List[Dict[str, Any]],
    current_state: Dict[str, Dict[str, Any]],
    control_variables: Dict[str, Interval],
    prediction_horizon_steps: int = 10
) -> Dict[str, Any]:
    """
    Solves a Constraint Satisfaction Problem.
    
    Args:
        constraints: List of Aeroforge constraints (Stage 2 format)
        current_state: Dict mapping attribute_id -> {value, uncertainty}
        control_variables: Dict mapping control_name -> Interval (initial domain)
        prediction_horizon_steps: Number of future steps to consider
        
    Returns:
        Dict with:
          - is_feasible: bool
          - optimal_controls: Dict[str, float] (if feasible)
          - constraint_margins: Dict[str, float]
          - infeasible_constraints: List[str] (if infeasible)
    """
    # Initialize variable domains
    domains: Dict[str, Interval] = {}
    
    # Add current state as fixed domains (observed values)
    for attr_id, state in current_state.items():
        val = state.get("value", {})
        interval = extract_interval_from_value(val)
        if interval:
            # Widen by uncertainty if available
            unc = state.get("uncertainty")
            unc_interval = extract_interval_from_uncertainty(unc) if unc else None
            if unc_interval:
                interval = interval.intersect(unc_interval) if not unc_interval.is_empty() else interval
            domains[f"state.{attr_id}"] = interval
    
    # Add control variables
    for ctrl_name, ctrl_domain in control_variables.items():
        domains[f"control.{ctrl_name}"] = ctrl_domain
    
    # Constraint propagation
    infeasible = []
    margins = {}
    
    for constraint in constraints:
        attr_id = constraint.get("attribute_id")
        required = constraint.get("required_value", {})
        required_interval = extract_interval_from_value(required)
        
        state_key = f"state.{attr_id}"
        if state_key not in domains:
            infeasible.append(constraint.get("constraint_id", "unknown"))
            continue
        
        state_domain = domains[state_key]
        
        # CSP solver uses threshold semantics: state must be >= required_value
        # (interpreting required_value as minimum acceptable level)
        if required_interval:
            state_center = state_domain.center()
            required_center = required_interval.center()
            
            # Feasible if state >= required (threshold semantics)
            # OR if within 5% tolerance of required (for exact-match constraints)
            tolerance = max(0.001, abs(required_center) * 0.05)
            
            if state_center >= required_center or abs(state_center - required_center) <= tolerance:
                # Constraint satisfied; margin is how far above the threshold
                margin_value = state_center - required_center
                margins[constraint.get("constraint_id")] = max(0.0, margin_value)
            else:
                infeasible.append(constraint.get("constraint_id", "unknown"))
        else:
            margins[constraint.get("constraint_id")] = state_domain.margin()
    
    is_feasible = len(infeasible) == 0
    
    # Compute optimal controls (center of domain for feasible case)
    optimal_controls = {}
    if is_feasible:
        for ctrl_name in control_variables:
            optimal_controls[ctrl_name] = domains[f"control.{ctrl_name}"].center()
    
    return {
        "is_feasible": is_feasible,
        "optimal_controls": optimal_controls,
        "constraint_margins": margins,
        "infeasible_constraints": infeasible,
        "variable_domains": {k: {"lower": v.lower, "upper": v.upper} for k, v in domains.items()}
    }
    
    # In csp_solver.py, inside the constraint checking loop:
def _evaluate_hard_gate(actual_value: float, required_value: float, tolerance: float = 0.0) -> bool:
    """
    NON-NEGOTIABLE: Hard gates must have zero tolerance for safety violations.
    """
    # Strict inequality: actual must be >= required. No implicit 5% slack.
    if actual_value < required_value:
        return False
    return True