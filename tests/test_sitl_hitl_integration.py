#!/usr/bin/env python3
"""
SITL HITL INTEGRATION TEST
Runs mock server in background, then runs HITL client.
"""

import os
import sys
import time
import subprocess
import signal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def main():
    print("=" * 70)
    print("SITL HITL INTEGRATION TEST")
    print("=" * 70)
    
    # Start mock server as subprocess
    print("\n[1/3] Starting mock PX4 SITL server...")
    server_proc = subprocess.Popen(
        [sys.executable, "examples/mock_px4_sitl.py"],
        cwd=os.path.join(os.path.dirname(__file__), '..'),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    
    # Give server time to start
    time.sleep(2.0)
    
    try:
        # Run HITL mission script
        print("[2/3] Running HITL mission script...")
        result = subprocess.run(
            [sys.executable, "examples/sitl_hitl_mission.py"],
            cwd=os.path.join(os.path.dirname(__file__), '..'),
            capture_output=True,
            text=True,
            timeout=60
        )
        
        print("\n--- HITL Script Output ---")
        print(result.stdout)
        if result.stderr:
            print("--- Errors ---")
            print(result.stderr)
        
        print("[3/3] Test Result:")
        if result.returncode == 0 and "ARMED SUCCESSFULLY" in result.stdout:
            print("✓ PASS: HITL pipeline validated against mock PX4 SITL")
            return True
        else:
            print(f"✗ FAIL: returncode={result.returncode}")
            return False
            
    except subprocess.TimeoutExpired:
        print("✗ FAIL: Test timed out")
        return False
    finally:
        server_proc.terminate()
        server_proc.wait(timeout=5)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
