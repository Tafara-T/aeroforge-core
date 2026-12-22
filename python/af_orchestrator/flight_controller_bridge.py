"""
STAGE 7B-1: Flight Controller Bridge

Bidirectional MAVLink v2 bridge to PX4/ArduPilot flight controllers.
Supports serial, UDP, and TCP connections.
"""

import time
from typing import Dict, Any, Optional, Callable
from pymavlink import mavutil

class FlightControllerBridge:
    """
    Manages MAVLink connection to a flight controller.
    """
    
    def __init__(self, connection_string: str = "udp:127.0.0.1:14540", baud: int = 115200):
        self.connection_string = connection_string
        self.baud = baud
        self.connection: Optional[mavutil.mavlink_connection] = None
        self._connected = False
        self._heartbeat_timeout_s = 5.0
        self._last_heartbeat_time = 0.0
    
    def connect(self) -> bool:
        """Establishes connection and waits for heartbeat."""
        try:
            self.connection = mavutil.mavlink_connection(self.connection_string, baud=self.baud)
            # Wait for heartbeat
            msg = self.connection.wait_heartbeat(timeout=self._heartbeat_timeout_s)
            if msg:
                self._connected = True
                self._last_heartbeat_time = time.time()
                return True
            return False
        except Exception:
            self._connected = False
            return False
    
    def disconnect(self):
        """Closes the connection."""
        if self.connection:
            try:
                self.connection.close()
            except Exception:
                pass
        self._connected = False
    
    def is_connected(self) -> bool:
        """Returns True only if connected AND heartbeat received within timeout."""
        if not self._connected:
            return False
        # Check if heartbeat is stale
        import time
        if time.time() - self._last_heartbeat_time > self._heartbeat_timeout_s:
            self._connected = False
            return False
        return True
    
    def receive_telemetry(self, timeout_s: float = 0.1) -> Optional[Dict[str, Any]]:
        """Receives the next MAVLink message and converts to Aeroforge format."""
        if not self.connection:
            return None
        try:
            msg = self.connection.recv_match(blocking=True, timeout=timeout_s)
            if msg is None:
                return None
            return self._convert_to_aeroforge(msg)
        except Exception:
            return None
    
    def _convert_to_aeroforge(self, msg) -> Dict[str, Any]:
        """Converts a MAVLink message to an AfStateUpdate-compatible dict."""
        msg_type = msg.get_type()
        timestamp = getattr(msg, '_timestamp', time.time())
        
        if msg_type == 'SYS_STATUS':
            return {
                "variable_name": "battery_level",
                "value": {"type": "Numerical", "value": {"magnitude": float(msg.battery_remaining), "unit": "%"}},
                "mavlink_type": msg_type,
                "timestamp": timestamp
            }
        elif msg_type == 'GPS_RAW_INT':
            return {
                "variable_name": "position",
                "value": {"type": "Structured", "value": {
                    "latitude": msg.lat / 1e7,
                    "longitude": msg.lon / 1e7,
                    "altitude": msg.alt / 1e3
                }},
                "mavlink_type": msg_type,
                "timestamp": timestamp
            }
        elif msg_type == 'ATTITUDE':
            return {
                "variable_name": "orientation",
                "value": {"type": "Structured", "value": {
                    "roll": msg.roll, "pitch": msg.pitch, "yaw": msg.yaw
                }},
                "mavlink_type": msg_type,
                "timestamp": timestamp
            }
        elif msg_type == 'HEARTBEAT':
            return {
                "variable_name": "flight_mode",
                "value": {"type": "Categorical", "value": str(msg.custom_mode)},
                "mavlink_type": msg_type,
                "timestamp": timestamp
            }
        
        return {
            "variable_name": f"mavlink_{msg_type.lower()}",
            "value": {"type": "Structured", "value": msg.to_dict()},
            "mavlink_type": msg_type,
            "timestamp": timestamp
        }
    
    def send_command_long(self, command: int, params: list) -> bool:
        """Sends a MAVLink COMMAND_LONG message."""
        if not self.connection:
            return False
        try:
            self.connection.mav.command_long_send(
                self.connection.target_system,
                self.connection.target_component,
                command, 0,  # confirmation
                *params[:7]  # up to 7 params
            )
            return True
        except Exception:
            return False