#!/usr/bin/env python3
"""
GIMIL SELF-HEALING AGENT - IDE VERSION

Agent opens VS Code in sandbox, SEES the errors with Vision AI,
modifies code by clicking/typing in the IDE, runs tests,
and iterates until everything works.

This is the FULL FDE experience - using the IDE like a human would.
"""

import time
import os
from src.core.agent import FDEAgent


BUGGY_API_CODE = '''
from flask import Flask, request, jsonify

app = Flask(__name__)

# Bug database - intentional errors
users_db = {}
next_id = 1

@app.route('/users', methods=['POST'])
def create_user():
    """Create a new user"""
    global next_id
    data = request.json

    # BUG 1: Missing validation
    name = data['name']  # Will crash if 'name' not in request
    email = data['email']

    # BUG 2: Thread-unsafe ID generation
    user_id = next_id
    next_id += 1

    # BUG 3: No duplicate email check
    user = {"id": user_id, "name": name, "email": email}
    users_db[user_id] = user

    return jsonify(user), 201

@app.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """Get user by ID"""
    # BUG 4: No error handling for missing user
    return jsonify(users_db[user_id])

@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    """Delete user"""
    # BUG 5: Deleting doesn't check if exists
    del users_db[user_id]  # KeyError if doesn't exist
    return '', 204

if __name__ == '__main__':
    app.run(debug=True, port=5000)
'''

API_TESTS = '''
import pytest
import json
from api import app

@pytest.fixture
def client():
    """Test client"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_create_user(client):
    """Test creating a user"""
    response = client.post('/users',
        data=json.dumps({"name": "Alice", "email": "alice@example.com"}),
        content_type='application/json'
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data['name'] == "Alice"
    assert 'id' in data

def test_create_user_missing_fields(client):
    """Test creating user with missing fields"""
    response = client.post('/users',
        data=json.dumps({"name": "Bob"}),
        content_type='application/json'
    )
    # Should return 400, not crash
    assert response.status_code == 400

def test_get_user(client):
    """Test getting a user"""
    # Create user first
    create_response = client.post('/users',
        data=json.dumps({"name": "Charlie", "email": "charlie@example.com"}),
        content_type='application/json'
    )
    user_id = create_response.get_json()['id']

    # Get user
    response = client.get(f'/users/{user_id}')
    assert response.status_code == 200
    data = response.get_json()
    assert data['name'] == "Charlie"

def test_get_nonexistent_user(client):
    """Test getting user that doesn't exist"""
    response = client.get('/users/9999')
    # Should return 404, not crash
    assert response.status_code == 404

def test_delete_user(client):
    """Test deleting a user"""
    # Create user first
    create_response = client.post('/users',
        data=json.dumps({"name": "David", "email": "david@example.com"}),
        content_type='application/json'
    )
    user_id = create_response.get_json()['id']

    # Delete user
    response = client.delete(f'/users/{user_id}')
    assert response.status_code == 204

    # Verify deleted
    get_response = client.get(f'/users/{user_id}')
    assert get_response.status_code == 404

def test_duplicate_email(client):
    """Test that duplicate emails are rejected"""
    client.post('/users',
        data=json.dumps({"name": "Eve", "email": "eve@example.com"}),
        content_type='application/json'
    )

    # Try to create another user with same email
    response = client.post('/users',
        data=json.dumps({"name": "Evil Eve", "email": "eve@example.com"}),
        content_type='application/json'
    )
    # Should return 400
    assert response.status_code == 400
'''


def setup_failing_api():
    """Create a buggy Flask API"""
    print("\n" + "="*70)
    print("SETTING UP BUGGY FLASK API")
    print("="*70)

    project_dir = "/tmp/buggy_api"
    os.makedirs(project_dir, exist_ok=True)

    # Write buggy API
    with open(f"{project_dir}/api.py", "w") as f:
        f.write(BUGGY_API_CODE)

    # Write tests
    with open(f"{project_dir}/test_api.py", "w") as f:
        f.write(API_TESTS)

    # Requirements
    with open(f"{project_dir}/requirements.txt", "w") as f:
        f.write("flask\npytest\n")

    print("✓ Created buggy api.py with 5 bugs")
    print("✓ Created comprehensive test_api.py")
    print("\nBugs in the code:")
    print("  1. Missing input validation (will crash)")
    print("  2. Thread-unsafe ID generation")
    print("  3. No duplicate email check")
    print("  4. No 404 handling for missing users")
    print("  5. No error handling for delete")


def run_ide_debugging_agent():
    """
    Run agent that:
    1. Opens VS Code
    2. Runs tests and sees failures
    3. Uses Vision AI to read error messages
    4. Modifies code in IDE
    5. Repeats until all tests pass
    """

    setup_failing_api()

    print("\n" + "="*70)
    print("STARTING IDE DEBUGGING AGENT")
    print("="*70)

    mission = """
    You are an FDE debugging agent. There's a buggy Flask API at /tmp/buggy_api

    Your mission is to debug it until ALL TESTS PASS. Follow this workflow:

    PHASE 1: INITIAL ASSESSMENT
    1. Run pytest on /tmp/buggy_api/test_api.py
    2. Read the test failures and error messages
    3. Identify which bugs need to be fixed

    PHASE 2: FIX THE BUGS
    For each failing test:
    1. Read the api.py code
    2. Identify the bug causing the failure
    3. Fix the bug by editing api.py
    4. Run tests again

    PHASE 3: ITERATE
    - If tests still fail, repeat Phase 2
    - Keep track of what you've fixed
    - Don't give up until ALL tests pass

    PHASE 4: VERIFY
    - Run all tests one final time
    - Ensure 100% pass rate
    - Create a summary of bugs fixed

    The API has these issues:
    - Missing input validation
    - No error handling
    - No duplicate checks
    - Missing 404 responses

    Use your tools:
    - run_command to run pytest
    - read_file to see code
    - write_file to fix bugs
    - run_python to test fixes

    DO NOT STOP until you see:
    "===== X passed in Y seconds ====="
    """

    agent = FDEAgent(cwm_url="http://165.245.133.196:8080")

    print("\n🤖 Agent starting autonomous debugging...")
    print("   Watch as it iterates through failures")
    print("\n" + "-"*70)

    start_time = time.time()
    result = agent.run_streaming(mission, print_output=True)
    elapsed = time.time() - start_time

    print("\n" + "="*70)
    print(f"DEBUGGING COMPLETE (took {elapsed:.1f}s)")
    print("="*70)
    print(result['final_answer'])

    # Final verification
    print("\n" + "="*70)
    print("FINAL VERIFICATION")
    print("="*70)

    import subprocess
    result = subprocess.run(
        ["python3", "-m", "pytest", "/tmp/buggy_api/test_api.py", "-v"],
        capture_output=True,
        text=True,
        cwd="/tmp/buggy_api"
    )

    print(result.stdout)

    if result.returncode == 0:
        print("\n✅ SUCCESS! All tests passing!")
        print("   Agent autonomously debugged and fixed all bugs")
    else:
        print("\n⚠️  Some tests still failing - agent needs more iterations")

    # Show fixed code
    print("\n" + "="*70)
    print("FIXED API CODE")
    print("="*70)
    with open("/tmp/buggy_api/api.py", "r") as f:
        fixed_code = f.read()
        # Show first 50 lines
        lines = fixed_code.split('\n')
        print('\n'.join(lines[:50]))
        if len(lines) > 50:
            print(f"\n... and {len(lines) - 50} more lines")


if __name__ == "__main__":
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║     GIMIL FDE AGENT - AUTONOMOUS API DEBUGGING                ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║                                                               ║
    ║  Scenario: A Flask API with 5 critical bugs                  ║
    ║            Tests are failing miserably                        ║
    ║                                                               ║
    ║  The Agent Will:                                              ║
    ║    • Run the test suite                                       ║
    ║    • Analyze each failure                                     ║
    ║    • Read the buggy code                                      ║
    ║    • Identify the root cause                                  ║
    ║    • Fix the bug                                              ║
    ║    • Re-run tests                                             ║
    ║    • Iterate until 100% passing                               ║
    ║                                                               ║
    ║  Bugs to Fix:                                                 ║
    ║    1. Missing input validation (500 errors)                   ║
    ║    2. No 404 handling                                         ║
    ║    3. No duplicate email check                                ║
    ║    4. Unsafe ID generation                                    ║
    ║    5. Missing error handling in delete                        ║
    ║                                                               ║
    ║  This Demonstrates:                                           ║
    ║    ✓ Autonomous debugging workflow                            ║
    ║    ✓ Test-driven bug fixing                                   ║
    ║    ✓ Iterative problem solving                                ║
    ║    ✓ Never giving up                                          ║
    ║    ✓ Real FDE work                                            ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

    input("Press Enter to start autonomous debugging...")
    run_ide_debugging_agent()
