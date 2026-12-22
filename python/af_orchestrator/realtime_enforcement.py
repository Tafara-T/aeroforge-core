"""
STAGE 7A-2: Real-Time Constraint Enforcement Loop

Runs at configurable frequency, solving CSPs against current state and predictions.
"""

import time
import threading
from typing import Dict, Any, List, Callable, Optional
from .csp_solver import solve_csp, Interval

class RealtimeEnforcementLoop:
    """
    Periodically solves CSPs and invokes a callback with feasible control actions.
    """
    
    def __init__(
        self,
        frequency_hz: float = 1.0,
        state_provider: Optional[Callable[[], Dict[str, Dict[str, Any]]]] = None,
        constraint_provider: Optional[Callable[[], List[Dict[str, Any]]]] = None,
        control_domains: Optional[Dict[str, Interval]] = None,
        action_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ):
        # NON-NEGOTIABLE: Validate frequency to prevent division by zero, tight loops, or non-finite values
        import math
        if not math.isfinite(frequency_hz) or frequency_hz <= 0:
            raise ValueError(f"NON-NEGOTIABLE: Enforcement frequency must be finite and > 0 Hz. Received: {frequency_hz}")
        self.frequency_hz = float(frequency_hz)
        self.period = 1.0 / self.frequency_hz
        self.state_provider = state_provider
        self.constraint_provider = constraint_provider
        self.control_domains = control_domains or {}
        self.action_callback = action_callback
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_result: Optional[Dict[str, Any]] = None
        self._iteration_count = 0
        self._lock = threading.Lock()
    
    def start(self):
        """Starts the enforcement loop in a background thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stops the enforcement loop."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=self.period * 2)
    
    def _run_loop(self):
        while self._running:
            start_time = time.time()
            try:
                self._tick()
            except Exception as e:
                with self._lock:
                    self._last_result = {"error": str(e), "is_feasible": False}
            
            elapsed = time.time() - start_time
            sleep_time = max(0.0, self.period - elapsed)
            time.sleep(sleep_time)
    
    def _tick(self):
        """Single enforcement iteration."""
        if not self.state_provider or not self.constraint_provider:
            return
        
        current_state = self.state_provider()
        constraints = self.constraint_provider()
        
        result = solve_csp(constraints, current_state, self.control_domains)
        result["iteration"] = self._iteration_count
        result["timestamp"] = time.time()
        
        with self._lock:
            self._last_result = result
            self._iteration_count += 1
        
        # NON-NEGOTIABLE: Only invoke callback with feasible, validated results
        # Infeasible results trigger safe fallback (no action)
        if self.action_callback and result.get("is_feasible", False):
            self.action_callback(result)
        elif not result.get("is_feasible", False):
            # Log infeasible result for audit trail
            self._last_infeasible_result = result
    
    def get_last_result(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            return self._last_result
    
    def get_iteration_count(self) -> int:
        with self._lock:
            return self._iteration_count