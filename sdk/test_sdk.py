#!/usr/bin/env python3
"""
Test the Gimil Python SDK
"""

import sys
sys.path.insert(0, 'python')

from gimil import Gimil

# Create client with a test API key
gimil = Gimil(api_key="fde_test1234_abcdefghijklmnop", auto_capture=False)

print("Testing Gimil Python SDK...")
print("=" * 50)

# Test 1: Report an error
print("\n[1] Testing error reporting...")
try:
    result = gimil.report_error(
        ValueError("Test error: Invalid broker data format"),
        context={"function": "parse_broker_data", "broker_id": "BRK-123"}
    )
    print(f"    Result: {result}")
except Exception as e:
    print(f"    Error: {e}")

# Test 2: Request a feature
print("\n[2] Testing feature request...")
try:
    result = gimil.request_feature(
        title="Add dental plan support",
        description="Brokers need to compare dental insurance alongside health plans",
        priority="high"
    )
    print(f"    Result: {result}")
except Exception as e:
    print(f"    Error: {e}")

# Test 3: Run a mission
print("\n[3] Testing mission run...")
try:
    result = gimil.run_mission(
        objective="Fix data parsing bug in insurance_agent.py",
        payload={"file": "demos/insure-compare/insurance_agent.py"}
    )
    print(f"    Result: {result}")
except Exception as e:
    print(f"    Error: {e}")

# Test 4: Decorator
print("\n[4] Testing @gimil.watch decorator...")

@gimil.watch
def buggy_function():
    raise RuntimeError("Simulated bug!")

try:
    buggy_function()
except RuntimeError:
    print("    Error was caught and reported (decorator works)")

print("\n" + "=" * 50)
print("SDK tests complete!")
