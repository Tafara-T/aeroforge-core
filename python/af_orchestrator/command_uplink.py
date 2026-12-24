"""
STAGE 7B-3: Command Uplink Manager

Translates Aeroforge task schedules into MAVLink commands with safety validation.
"""

import time
import math
from typing import Dict, Any, List, Optional
from .flight_controller_bridge import FlightControllerBridge

# MAVLink command IDs
MAV_CMD_NAV_WAYPOINT = 16
MAV_CMD_NAV_TAKEOFF = 22
MAV_CMD_NAV_LAND = 21
MAV_CMD_DO_SET_MODE = 176

class CommandUplinkManager:
    """
    Validates and uplinks commands to the flight controller.
    """
    
    def __init__(self, bridge: FlightControllerBridge):
        self.bridge = bridge
        self.command_log: List[Dict[str, Any]] = []
        self.pending_acks: Dict[int, Dict[str, Any]] = {}
    
    def validate_command(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Validates a command against safety constraints before uplink."""
        validation = {
            "command_id": command.get("command_id"),
            "is_valid": True,
            "violations": []
        }
        
        # Safety checks
        if command.get("type") == "WAYPOINT":
            alt = command.get("altitude_m", 0)
            if alt < 0:
                validation["is_valid"] = False
                validation["violations"].append("Negative altitude not permitted")
            if alt > 120:
                validation["violations"].append("Altitude exceeds 120m regulatory limit")
                validation["is_valid"] = False
        
        return validation
    
    def uplink_waypoint(self, lat: float, lon: float, alt_m: float, seq: int) -> bool:
        """Uplinks a single waypoint."""
        command = {
            "command_id": f"WP-{seq}",
            "type": "WAYPOINT",
            "latitude": lat,
            "longitude": lon,
            "altitude_m": alt_m,
            "sequence": seq
        }
        
        validation = self.validate_command(command)
        if not validation["is_valid"]:
            self.command_log.append({**command, "status": "REJECTED", "violations": validation["violations"]})
            return False
        
        # NON-NEGOTIABLE: Validate all numeric parameters are finite
        if not (math.isfinite(lat) and math.isfinite(lon) and math.isfinite(alt_m)):
            self.command_log.append({
                **command,
                "status": "REJECTED",
                "reason": f"Non-finite coordinates rejected: lat={lat}, lon={lon}, alt={alt_m}"
            })
            return False
        
        # NON-NEGOTIABLE: Validate geographic bounds
        if not (-90.0 <= lat <= 90.0):
            self.command_log.append({
                **command,
                "status": "REJECTED",
                "reason": f"Invalid latitude: {lat} (must be between -90.0 and 90.0)"
            })
            return False
            
        if not (-180.0 <= lon <= 180.0):
            self.command_log.append({
                **command,
                "status": "REJECTED",
                "reason": f"Invalid longitude: {lon} (must be between -180.0 and 180.0)"
            })
            return False
        
        if not self.bridge.is_connected():
            self.command_log.append({**command, "status": "NO_CONNECTION"})
            return False
        
        # Send via MAVLink MISSION_ITEM
        try:
            self.bridge.connection.mav.mission_item_send(
                self.bridge.connection.target_system,
                self.bridge.connection.target_component,
                seq, 0,  # frame, current
                MAV_CMD_NAV_WAYPOINT,
                0,  # command (auto)
                1,  # autocontinue
                0, 0, 0, 0,  # params (not used for basic waypoint)
                lat, lon, alt_m
            )
            self.command_log.append({**command, "status": "SENT", "timestamp": time.time()})
            return True
        except Exception as e:
            self.command_log.append({**command, "status": "ERROR", "error": str(e)})
            return False
    
    def uplink_takeoff(self, alt_m: float) -> bool:
        """Commands takeoff to specified altitude with safety validation."""
        # NON-NEGOTIABLE: Validate connection before sending commands
        if not self.bridge.is_connected():
            self.command_log.append({
                "command": "TAKEOFF",
                "status": "REJECTED",
                "reason": "Flight controller bridge is not connected",
                "timestamp": time.time()
            })
            return False
        
        # NON-NEGOTIABLE: Validate altitude bounds and reject NaN/Inf
        MAX_SAFE_ALTITUDE_M = 120.0
        if not math.isfinite(alt_m):
            self.command_log.append({
                "command": "TAKEOFF",
                "status": "REJECTED",
                "reason": f"Non-finite altitude rejected: {alt_m}",
                "timestamp": time.time()
            })
            return False
        if alt_m < 0.0:
            self.command_log.append({
                "command": "TAKEOFF",
                "status": "REJECTED",
                "reason": f"Negative altitude rejected: {alt_m}m",
                "timestamp": time.time()
            })
            return False
        if alt_m > MAX_SAFE_ALTITUDE_M:
            self.command_log.append({
                "command": "TAKEOFF",
                "status": "REJECTED",
                "reason": f"Altitude exceeds safe limit ({MAX_SAFE_ALTITUDE_M}m): {alt_m}m",
                "timestamp": time.time()
            })
            return False
        
        return self.bridge.send_command_long(MAV_CMD_NAV_TAKEOFF, [0, 0, 0, 0, 0, 0, alt_m])
    
    def uplink_land(self) -> bool:
        """Commands landing with connection validation."""
        if not self.bridge.is_connected():
            self.command_log.append({
                "command": "LAND",
                "status": "REJECTED",
                "reason": "Flight controller bridge is not connected",
                "timestamp": time.time()
            })
            return False
        return self.bridge.send_command_long(MAV_CMD_NAV_LAND, [0, 0, 0, 0, 0, 0, 0])
    
    def get_command_log(self) -> List[Dict[str, Any]]:
        return self.command_log.copy()