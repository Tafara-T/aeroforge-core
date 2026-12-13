"""
STAGE 7B-4: Latency & Jitter Monitor

Tracks round-trip latency for telemetry→decision→command loops.
"""

import time
import statistics
from typing import Dict, Any, List, Optional

class LatencyMonitor:
    """
    Monitors communication latency and detects degradation.
    """
    
    def __init__(self, max_acceptable_latency_ms: float = 100.0, window_size: int = 100):
        self.max_acceptable_latency_ms = max_acceptable_latency_ms
        self.window_size = window_size
        self.latency_samples: List[float] = []
        self.pending_requests: Dict[str, float] = {}
        self._degraded = False
    
    def mark_request_sent(self, request_id: str):
        """Marks the start of a request-response cycle."""
        self.pending_requests[request_id] = time.time()
    
    def mark_response_received(self, request_id: str) -> Optional[float]:
        """Marks the completion of a request-response cycle. Returns latency in ms."""
        if request_id not in self.pending_requests:
            return None
        sent_time = self.pending_requests.pop(request_id)
        latency_ms = (time.time() - sent_time) * 1000.0
        
        self.latency_samples.append(latency_ms)
        if len(self.latency_samples) > self.window_size:
            self.latency_samples = self.latency_samples[-self.window_size:]
        
        self._update_degraded_status()
        return latency_ms
    
    def _update_degraded_status(self):
        """Updates degraded status based on recent latency."""
        if not self.latency_samples:
            self._degraded = False
            return
        recent = self.latency_samples[-10:]
        avg = statistics.mean(recent)
        self._degraded = avg > self.max_acceptable_latency_ms
    
    def is_degraded(self) -> bool:
        return self._degraded
    
    def get_stats(self) -> Dict[str, Any]:
        """Returns latency statistics."""
        if not self.latency_samples:
            return {"sample_count": 0, "status": "NO_DATA"}
        
        return {
            "sample_count": len(self.latency_samples),
            "mean_ms": round(statistics.mean(self.latency_samples), 2),
            "median_ms": round(statistics.median(self.latency_samples), 2),
            "stdev_ms": round(statistics.stdev(self.latency_samples), 2) if len(self.latency_samples) > 1 else 0.0,
            "max_ms": round(max(self.latency_samples), 2),
            "min_ms": round(min(self.latency_samples), 2),
            "p95_ms": round(sorted(self.latency_samples)[int(len(self.latency_samples) * 0.95)], 2),
            "is_degraded": self._degraded,
            "threshold_ms": self.max_acceptable_latency_ms
        }