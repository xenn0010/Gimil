#!/usr/bin/env python3
"""
Setup a test repository with a bug for the autonomous agent to fix.
This creates a complete GitHub-style workflow locally.
"""

import os
import subprocess
import shutil

TEST_REPO_PATH = "/tmp/test_repo_for_agent"

# Simple Flask API with a bug
BUGGY_API = '''
from flask import Flask, request, jsonify

app = Flask(__name__)

users = []
next_id = 1

@app.route('/api/users', methods=['GET'])
def get_users():
    """Get all users"""
    return jsonify({"users": users, "total": len(users)})

@app.route('/api/users', methods=['POST'])
def create_user():
    """Create a new user"""
    global next_id

    data = request.get_json()

    # BUG 1: No validation - will crash if name/email missing
    name = data['name']
    email = data['email']

    # BUG 2: No duplicate email check
    user = {
        "id": next_id,
        "name": name,
        "email": email
    }

    users.append(user)
    next_id += 1

    return jsonify(user), 201

@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """Get user by ID"""
    # BUG 3: No error handling - crashes on missing user
    user = next((u for u in users if u['id'] == user_id), None)
    return jsonify(user)

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    """Delete user"""
    global users
    # BUG 4: No validation - doesn't check if user exists
    users = [u for u in users if u['id'] != user_id]
    return '', 204

if __name__ == '__main__':
    app.run(debug=True, port=5000)
'''

# Tests that will FAIL due to the bugs
TESTS = '''
import pytest
import json
from api import app

@pytest.fixture
def client():
    """Test client"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_get_users_empty(client):
    """Test getting users when empty"""
    response = client.get('/api/users')
    assert response.status_code == 200
    data = response.get_json()
    assert data['users'] == []
    assert data['total'] == 0

def test_create_user_success(client):
    """Test creating a user"""
    response = client.post('/api/users',
        data=json.dumps({"name": "Alice", "email": "alice@test.com"}),
        content_type='application/json'
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data['name'] == "Alice"
    assert data['email'] == "alice@test.com"
    assert 'id' in data

def test_create_user_missing_name(client):
    """Test creating user without name - should return 400"""
    response = client.post('/api/users',
        data=json.dumps({"email": "bob@test.com"}),
        content_type='application/json'
    )
    # Should return 400, not crash
    assert response.status_code == 400

def test_create_user_missing_email(client):
    """Test creating user without email - should return 400"""
    response = client.post('/api/users',
        data=json.dumps({"name": "Charlie"}),
        content_type='application/json'
    )
    assert response.status_code == 400

def test_duplicate_email(client):
    """Test duplicate email prevention"""
    client.post('/api/users',
        data=json.dumps({"name": "Dave", "email": "dave@test.com"}),
        content_type='application/json'
    )

    # Try to create another user with same email
    response = client.post('/api/users',
        data=json.dumps({"name": "Evil Dave", "email": "dave@test.com"}),
        content_type='application/json'
    )
    assert response.status_code == 400

def test_get_user_success(client):
    """Test getting a specific user"""
    # Create user
    create_response = client.post('/api/users',
        data=json.dumps({"name": "Eve", "email": "eve@test.com"}),
        content_type='application/json'
    )
    user_id = create_response.get_json()['id']

    # Get user
    response = client.get(f'/api/users/{user_id}')
    assert response.status_code == 200
    data = response.get_json()
    assert data['name'] == "Eve"

def test_get_user_not_found(client):
    """Test getting non-existent user - should return 404"""
    response = client.get('/api/users/9999')
    assert response.status_code == 404

def test_delete_user_success(client):
    """Test deleting a user"""
    # Create user
    create_response = client.post('/api/users',
        data=json.dumps({"name": "Frank", "email": "frank@test.com"}),
        content_type='application/json'
    )
    user_id = create_response.get_json()['id']

    # Delete user
    response = client.delete(f'/api/users/{user_id}')
    assert response.status_code == 204

    # Verify deleted
    get_response = client.get(f'/api/users/{user_id}')
    assert get_response.status_code == 404
'''

# GitHub-style issue description
ISSUE_DESCRIPTION = '''
# Bug Report: API Missing Error Handling

## Description
The `/api/users` endpoint is crashing when invalid data is sent and doesn't properly handle missing users.

## Steps to Reproduce
1. POST to `/api/users` without `name` field → Crashes with KeyError
2. POST to `/api/users` without `email` field → Crashes with KeyError
3. POST duplicate email → Accepts it (should reject)
4. GET `/api/users/9999` (non-existent) → Returns `null` instead of 404
5. DELETE non-existent user → Succeeds silently (should return 404)

## Expected Behavior
- Missing fields should return 400 Bad Request
- Duplicate emails should return 400 Bad Request
- Missing users should return 404 Not Found
- All operations should have proper error handling

## Current Test Results
```
FAILED test_create_user_missing_name - KeyError: 'name'
FAILED test_create_user_missing_email - KeyError: 'email'
FAILED test_duplicate_email - Expected 400, got 201
FAILED test_get_user_not_found - Expected 404, got 200
```

## Fix Required
Add input validation and error handling to all endpoints.
'''

README = '''
# Test API for Autonomous Agent

This is a simple Flask API with intentional bugs for testing the autonomous FDE agent.

## Bugs to Fix
1. Missing input validation (crashes on missing fields)
2. No duplicate email check
3. No 404 handling for missing users
4. No validation in delete endpoint

## Setup
```bash
pip install flask pytest
```

## Run Tests
```bash
pytest test_api.py -v
```

## The Agent Should
1. Clone this repo
2. Read the issue
3. Fix all bugs
4. Run tests until they pass
5. Create a PR
'''


def setup_test_repo():
    """Create a test repository with bugs"""

    print("\n" + "="*70)
    print("SETTING UP TEST REPOSITORY")
    print("="*70)

    # Remove old repo if exists
    if os.path.exists(TEST_REPO_PATH):
        shutil.rmtree(TEST_REPO_PATH)

    # Create directory
    os.makedirs(TEST_REPO_PATH)

    # Write files
    with open(f"{TEST_REPO_PATH}/api.py", "w") as f:
        f.write(BUGGY_API)

    with open(f"{TEST_REPO_PATH}/test_api.py", "w") as f:
        f.write(TESTS)

    with open(f"{TEST_REPO_PATH}/README.md", "w") as f:
        f.write(README)

    with open(f"{TEST_REPO_PATH}/requirements.txt", "w") as f:
        f.write("flask\npytest\n")

    with open(f"{TEST_REPO_PATH}/ISSUE.md", "w") as f:
        f.write(ISSUE_DESCRIPTION)

    # Initialize git repo
    os.chdir(TEST_REPO_PATH)
    subprocess.run(["git", "init"], check=True)
    subprocess.run(["git", "add", "."], check=True)
    subprocess.run(["git", "commit", "-m", "Initial commit with bugs"], check=True)

    print(f"\n✓ Created test repository at: {TEST_REPO_PATH}")
    print("✓ Repository has 4 bugs")
    print("✓ Tests are failing")
    print(f"\n📄 Issue description: {TEST_REPO_PATH}/ISSUE.md")

    # Run tests to show they fail
    print("\n" + "="*70)
    print("RUNNING TESTS (THESE SHOULD FAIL)")
    print("="*70)

    result = subprocess.run(
        ["python3", "-m", "pytest", "test_api.py", "-v"],
        capture_output=True,
        text=True
    )

    print(result.stdout)

    if result.returncode != 0:
        print("\n✓ Tests are failing as expected")
        print(f"\nThe agent should fix these bugs!")

    print("\n" + "="*70)
    print("READY FOR AUTONOMOUS AGENT")
    print("="*70)
    print(f"\nRun the agent with:")
    print(f"  TARGET_REPO={TEST_REPO_PATH} python3 demo_autonomous_repo_agent.py")
    print(f"\nOr just run:")
    print(f"  python3 demo_autonomous_repo_agent.py")
    print(f"  (it will default to this test repo)")


if __name__ == "__main__":
    setup_test_repo()
