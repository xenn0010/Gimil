#!/usr/bin/env python3
"""
GIMIL SELF-HEALING AGENT DEMO

An agent keeps failing. This agent:
1. Opens IDE in sandbox
2. Reads the error
3. Modifies the code
4. Runs tests
5. Debugs failures
6. Repeats until it WORKS
7. Deploys when ready

This is what FDEs do all day - debug until it works.
"""

import time
from src.core.agent import FDEAgent

# The buggy code that keeps failing
BUGGY_CODE = '''
def calculate_discount(price, discount_percent):
    """Calculate discounted price"""
    discount = price * discount_percent  # BUG: Should divide by 100
    return price - discount

def process_order(items):
    """Process order with discounts"""
    total = 0
    for item in items:
        price = item['price']
        discount = item.get('discount', 0)
        discounted = calculate_discount(price, discount)
        total += discounted
    return total

# Test
if __name__ == "__main__":
    order = [
        {"name": "Laptop", "price": 1000, "discount": 10},
        {"name": "Mouse", "price": 50, "discount": 20}
    ]
    total = process_order(order)
    print(f"Total: ${total}")

    # Expected: $940 (1000*0.9 + 50*0.8 = 900 + 40)
    # But this will output wrong amount due to bug
    assert total == 940, f"Expected $940 but got ${total}"
'''

TEST_CODE = '''
import pytest
from shopping import calculate_discount, process_order

def test_calculate_discount():
    """Test discount calculation"""
    assert calculate_discount(100, 10) == 90
    assert calculate_discount(50, 20) == 40
    assert calculate_discount(200, 0) == 200

def test_process_order():
    """Test order processing"""
    order = [
        {"name": "Item1", "price": 100, "discount": 10},
        {"name": "Item2", "price": 50, "discount": 20}
    ]
    total = process_order(order)
    assert total == 130  # 90 + 40

def test_no_discount():
    """Test order with no discounts"""
    order = [{"name": "Item", "price": 100}]
    assert process_order(order) == 100
'''


def setup_failing_project():
    """Create a project that will fail tests"""
    print("\n" + "="*70)
    print("SETTING UP FAILING PROJECT")
    print("="*70)

    # Create project structure
    import os
    os.makedirs("/tmp/failing_project", exist_ok=True)

    # Write buggy code
    with open("/tmp/failing_project/shopping.py", "w") as f:
        f.write(BUGGY_CODE)

    # Write tests
    with open("/tmp/failing_project/test_shopping.py", "w") as f:
        f.write(TEST_CODE)

    # Create requirements
    with open("/tmp/failing_project/requirements.txt", "w") as f:
        f.write("pytest\n")

    print("✓ Created buggy shopping.py")
    print("✓ Created test_shopping.py")
    print("✓ Project has a bug: discount calculation is wrong")
    print("\nExpected behavior:")
    print("  - Tests should FAIL")
    print("  - Agent should find the bug")
    print("  - Agent should fix it")
    print("  - Tests should PASS")
    print("  - Agent should deploy")


def run_self_healing_agent():
    """Run the self-healing agent"""

    setup_failing_project()

    print("\n" + "="*70)
    print("STARTING SELF-HEALING AGENT")
    print("="*70)

    mission = """
    You are a debugging agent. There's a failing project at /tmp/failing_project

    Your mission:
    1. Run the tests to see what's failing
    2. Read the code and identify the bug
    3. Fix the bug in shopping.py
    4. Run tests again to verify the fix
    5. If tests still fail, debug further and repeat
    6. When all tests pass, create a summary report

    DO NOT STOP until all tests pass.

    The project has:
    - shopping.py (buggy code)
    - test_shopping.py (tests that will fail)
    - requirements.txt

    Use your tools to:
    - Run commands (pytest)
    - Read/write files
    - Keep iterating until success
    """

    # Create agent with all tools
    agent = FDEAgent(cwm_url="http://165.245.133.196:8080")

    print("\n🤖 Agent starting debugging loop...")
    print("   (This may take a few minutes)")
    print("\n" + "-"*70)

    # Run the agent
    result = agent.run_streaming(mission, print_output=True)

    print("\n" + "="*70)
    print("FINAL RESULT")
    print("="*70)
    print(result['final_answer'])

    # Verify the fix worked
    print("\n" + "="*70)
    print("VERIFICATION")
    print("="*70)

    import subprocess
    test_result = subprocess.run(
        ["python3", "-m", "pytest", "/tmp/failing_project/test_shopping.py", "-v"],
        capture_output=True,
        text=True
    )

    if test_result.returncode == 0:
        print("✅ ALL TESTS PASSED!")
        print("   Agent successfully debugged and fixed the code")
    else:
        print("❌ Tests still failing")
        print(test_result.stdout)

    # Show the fixed code
    print("\n" + "="*70)
    print("FIXED CODE")
    print("="*70)
    with open("/tmp/failing_project/shopping.py", "r") as f:
        print(f.read())


if __name__ == "__main__":
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║          GIMIL SELF-HEALING AGENT DEMONSTRATION               ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║                                                               ║
    ║  Scenario: A buggy shopping cart has failing tests          ║
    ║                                                               ║
    ║  The Agent Will:                                              ║
    ║    1. Run tests and see failures                              ║
    ║    2. Read the error messages                                 ║
    ║    3. Analyze the code to find the bug                        ║
    ║    4. Fix the bug                                             ║
    ║    5. Run tests again                                         ║
    ║    6. Repeat until ALL TESTS PASS                             ║
    ║                                                               ║
    ║  This demonstrates:                                           ║
    ║    • Autonomous debugging                                     ║
    ║    • Error analysis                                           ║
    ║    • Code modification                                        ║
    ║    • Iterative problem solving                                ║
    ║    • Never giving up until it works                           ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

    print("Starting self-healing agent...")
    run_self_healing_agent()
