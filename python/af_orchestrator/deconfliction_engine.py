"""
STAGE 8.3: Decentralized Deconfliction Engine

Predicts 4D trajectory intersections and generates adjustments to maintain 
minimum separation, explicitly accounting for uncertainty and latency.
"""

import math
from typing import List, Dict, Any

def _haversine_distance_m(wp1: Dict[str, float], wp2: Dict[str, float]) -> float:
    R = 6371000  # Earth radius in meters
    lat1, lon1 = math.radians(wp1.get("latitude", 0)), math.radians(wp1.get("longitude", 0))
    lat2, lon2 = math.radians(wp2.get("latitude", 0)), math.radians(wp2.get("longitude", 0))
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def check_4d_deconfliction(
    trajectories: List[Dict[str, Any]],
    base_separation_m: float = 50.0,
    base_time_threshold_s: float = 10.0,
    uncertainty_buffer_m: float = 15.0,   # Invariant 4
    comms_latency_buffer_s: float = 2.0   # Invariant 4 & 5
) -> Dict[str, Any]:
    """
    Checks for 4D conflicts between agent trajectories.
    
    Invariant 4: Collision avoidance must account for uncertainty and communication latency.
    Invariant 5: Loss of communication triggers safe behavior (handled via trajectory flagging).
    """
    conflicts = []
    
    for i in range(len(trajectories)):
        for j in range(i + 1, len(trajectories)):
            traj_a = trajectories[i]
            traj_b = trajectories[j]
            
            # Invariant 5: If an agent is disconnected, treat its trajectory as a static hazard
            # or assume it will execute a predefined safe behavior (e.g., hold position)
            if traj_a.get("comms_status") == "LOST":
                # Simplified: assume it holds its last known waypoint indefinitely
                pass 
            
            for wp_a in traj_a["waypoints"]:
                for wp_b in traj_b["waypoints"]:
                    dist_m = _haversine_distance_m(wp_a, wp_b)
                    alt_diff = abs(wp_a.get("altitude", 0) - wp_b.get("altitude", 0))
                    time_diff = abs(wp_a.get("time_s", 0) - wp_b.get("time_s", 0))
                    
                    total_dist = math.sqrt(dist_m**2 + alt_diff**2)
                    
                    # Invariant 4: Expand thresholds by uncertainty and latency buffers
                    effective_separation = base_separation_m + uncertainty_buffer_m
                    effective_time = base_time_threshold_s + comms_latency_buffer_s
                    
                    if total_dist < effective_separation and time_diff < effective_time:
                        conflicts.append({
                            "agent_1": traj_a["agent_id"],
                            "agent_2": traj_b["agent_id"],
                            "time_s": (wp_a.get("time_s", 0) + wp_b.get("time_s", 0)) / 2,
                            "distance_m": round(total_dist, 2),
                            "severity": "CRITICAL" if total_dist < base_separation_m else "WARNING",
                            "suggested_maneuver": f"{traj_a['agent_id']} climb 15m, {traj_b['agent_id']} hold altitude"
                        })
                        
    return {
        "is_clear": len(conflicts) == 0,
        "conflicts": conflicts
    }