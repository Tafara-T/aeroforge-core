"""
STAGE 8.1: Swarm State Manager

Aggregates RealityModel snapshots across multiple entities and maintains
a global swarm topology graph. Strictly enforces agent health based on 
telemetry freshness and independent validation.
"""

from typing import Dict, List, Any, Optional
import math
import time

class SwarmStateManager:
    """Manages the global state and topology of a multi-agent swarm."""
    
    def __init__(self, max_stale_time_s: float = 5.0):
        self.agent_states: Dict[str, Dict[str, Any]] = {}
        self.topology: Dict[str, List[str]] = {}
        self.max_stale_time_s = max_stale_time_s  # Invariant 2: Stale = unhealthy
    
    def update_agent_state(self, agent_id: str, state: Dict[str, Any], current_time_s: float):
        """
        Updates the reality snapshot for a specific agent.
        Invariant 1: Every agent maintains an independently validated state.
        """
        state["_last_updated_s"] = current_time_s
        self.agent_states[agent_id] = state
        self._update_topology()
    
    def remove_agent(self, agent_id: str):
        """Removes an agent from the swarm state (e.g., catastrophic failure)."""
        if agent_id in self.agent_states:
            del self.agent_states[agent_id]
        if agent_id in self.topology:
            del self.topology[agent_id]
        for neighbors in self.topology.values():
            if agent_id in neighbors:
                neighbors.remove(agent_id)
    
    def is_agent_healthy(self, agent_id: str, current_time_s: float) -> bool:
        """
        Invariant 2: Stale or disconnected agents cannot be treated as healthy.
        """
        state = self.agent_states.get(agent_id)
        if not state:
            return False
        
        # Check telemetry freshness
        last_update = state.get("_last_updated_s", 0.0)
        if (current_time_s - last_update) > self.max_stale_time_s:
            return False
        
        # NON-NEGOTIABLE: Fail-closed. Missing safety data defaults to UNHEALTHY.
        # Do NOT default to 100.0. If missing, it evaluates to 0.0 or fails the check.
        battery_val = state.get("battery_level", {}).get("value", {}).get("value", 0.0)
        status = state.get("status", "UNKNOWN")
        
        return battery_val > 20.0 and status == "OK"
    
    def get_healthy_agents(self, current_time_s: float) -> List[str]:
        return [aid for aid in self.agent_states if self.is_agent_healthy(aid, current_time_s)]
    
    def get_agent_state(self, agent_id: str) -> Optional[Dict[str, Any]]:
        return self.agent_states.get(agent_id)
    
    def _update_topology(self):
        """Computes a proximity graph based on agent positions."""
        self.topology = {agent: [] for agent in self.agent_states}
        agents = list(self.agent_states.keys())
        
        for i in range(len(agents)):
            for j in range(i + 1, len(agents)):
                a1, a2 = agents[i], agents[j]
                pos1 = self.agent_states[a1].get("position", {}).get("value", {})
                pos2 = self.agent_states[a2].get("position", {}).get("value", {})
                
                if "latitude" in pos1 and "latitude" in pos2:
                    dist = math.sqrt((pos1["latitude"] - pos2["latitude"])**2 + 
                                   (pos1["longitude"] - pos2["longitude"])**2)
                    if dist < 0.1:  # ~10km threshold
                        self.topology[a1].append(a2)
                        self.topology[a2].append(a1)
    
    def get_topology(self) -> Dict[str, List[str]]:
        return self.topology.copy()