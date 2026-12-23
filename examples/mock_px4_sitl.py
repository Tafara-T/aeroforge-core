#!/usr/bin/env python3
"""
MOCK PX4 SITL SERVER (TCP, fixed uint32 overflow)
"""

import time
import threading
from pymavlink import mavutil

class MockPX4SITL:
    def __init__(self, port=5760):
        self.port = port
        self.battery_remaining = 85.0
        self.is_armed = False
        self._running = False
        self._mav = None
        self._threads = []
        self._start_time = time.time()
    
    def start(self):
        self._mav = mavutil.mavlink_connection(f"tcpin:0.0.0.0:{self.port}")
        self._running = True
        print(f"[MockPX4] TCP server listening on port {self.port}")
        
        print("[MockPX4] Waiting for TCP connection...")
        time.sleep(2.0)
        print("[MockPX4] Client connected")
        
        t1 = threading.Thread(target=self._heartbeat_loop, daemon=True)
        t2 = threading.Thread(target=self._telemetry_loop, daemon=True)
        t1.start()
        t2.start()
        self._threads = [t1, t2]
    
    def stop(self):
        self._running = False
        for t in self._threads:
            t.join(timeout=1.0)
    
    def _heartbeat_loop(self):
        while self._running:
            try:
                self._mav.mav.heartbeat_send(
                    mavutil.mavlink.MAV_TYPE_QUADROTOR,
                    mavutil.mavlink.MAV_AUTOPILOT_PX4,
                    mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
                    0,
                    mavutil.mavlink.MAV_STATE_ACTIVE
                )
            except Exception as e:
                print(f"[MockPX4] Heartbeat error: {e}")
            time.sleep(1.0)
    
    def _telemetry_loop(self):
        while self._running:
            try:
                # Use relative time to avoid uint32 overflow
                boot_time_ms = int((time.time() - self._start_time) * 1000) % 4294967295
                
                # SYS_STATUS
                self._mav.mav.sys_status_send(
                    1, 1, 1,  # sensors present/enabled/health
                    100,      # load
                    12000,    # voltage mV
                    100,      # current cA
                    int(self.battery_remaining),
                    0, 0, 0, 0, 0, 0
                )
                
                # GLOBAL_POSITION_INT
                self._mav.mav.global_position_int_send(
                    boot_time_ms,
                    377749000,   # lat
                    -1224194000, # lon
                    400000,      # alt AMSL mm
                    100000,      # relative alt mm
                    0, 0, 0, 18000
                )
                
                # Check for commands
                msg = self._mav.recv_match(type='COMMAND_LONG', blocking=False)
                if msg:
                    self._handle_command(msg)
                
            except Exception as e:
                print(f"[MockPX4] Telemetry error: {e}")
            
            time.sleep(2.0)
    
    def _handle_command(self, msg):
        cmd_names = {
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM: "ARM/DISARM",
            mavutil.mavlink.MAV_CMD_NAV_TAKEOFF: "TAKEOFF",
            mavutil.mavlink.MAV_CMD_NAV_LAND: "LAND",
        }
        print(f"[MockPX4] Command: {cmd_names.get(msg.command, msg.command)}")
        
        result = mavutil.mavlink.MAV_RESULT_ACCEPTED
        
        if msg.command == mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM:
            self.is_armed = (msg.param1 == 1.0)
        elif msg.command == mavutil.mavlink.MAV_CMD_NAV_TAKEOFF:
            if not self.is_armed:
                result = mavutil.mavlink.MAV_RESULT_DENIED
        
        self._mav.mav.command_ack_send(msg.command, result)


if __name__ == "__main__":
    server = MockPX4SITL(port=5760)
    server.start()
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        server.stop()
