#!/usr/bin/env python3
"""
GIMIL AUTONOMOUS REPO AGENT

This agent:
1. Clones a GitHub repository
2. Analyzes issues or receives tasks
3. Creates a new branch
4. Makes code changes to fix bugs/add features
5. Runs tests to verify the fix
6. Commits the changes
7. Pushes to GitHub
8. Creates a Pull Request
9. (Optional) Auto-deploys if tests pass

This is a FULL FDE workflow - autonomous development from issue to deployment.
"""

import os
import time
from src.core.agent import FDEAgent
from src.core.config import settings


def demo_fix_github_issue():
    """
    Scenario: Agent receives a GitHub issue, fixes it, and creates PR.
    """

    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║     GIMIL AUTONOMOUS REPO AGENT                               ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║                                                               ║
    ║  Scenario: Fix a bug reported in a GitHub issue              ║
    ║                                                               ║
    ║  The Agent Will:                                              ║
    ║    1. Clone the repository                                    ║
    ║    2. Read the issue description                              ║
    ║    3. Analyze the codebase                                    ║
    ║    4. Create a new feature branch                             ║
    ║    5. Fix the bug                                             ║
    ║    6. Run tests to verify the fix                             ║
    ║    7. Commit the changes                                      ║
    ║    8. Push to GitHub                                          ║
    ║    9. Create a Pull Request                                   ║
    ║   10. (Optional) Auto-deploy if tests pass                    ║
    ║                                                               ║
    ║  This Demonstrates:                                           ║
    ║    ✓ Full autonomous development cycle                        ║
    ║    ✓ GitHub integration (clone, branch, PR)                   ║
    ║    ✓ Test-driven development                                  ║
    ║    ✓ CI/CD automation                                         ║
    ║    ✓ Real FDE workflow                                        ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

    # Example configuration
    REPO_URL = os.getenv("TARGET_REPO", "https://github.com/yourusername/your-repo")
    ISSUE_NUMBER = os.getenv("ISSUE_NUMBER", "1")

    github_token = os.getenv("GITHUB_TOKEN", settings.GITHUB_TOKEN)

    if not github_token:
        print("⚠️  GITHUB_TOKEN not set. The agent will work locally but cannot push/PR.")
        print("   Set GITHUB_TOKEN in .env or environment to enable full workflow.")
        print("\nContinuing with local-only demo...")

    mission = f"""
    You are an autonomous FDE agent tasked with fixing a GitHub issue.

    REPOSITORY: {REPO_URL}
    ISSUE NUMBER: #{ISSUE_NUMBER}

    YOUR MISSION - COMPLETE AUTONOMOUS WORKFLOW:

    PHASE 1: SETUP
    1. Clone the repository to /tmp/repo_workspace
    2. Read the GitHub issue #{ISSUE_NUMBER} using: gh issue view {ISSUE_NUMBER}
    3. Understand what needs to be fixed/implemented

    PHASE 2: ANALYSIS
    1. Analyze the codebase structure
    2. Identify which files need to be modified
    3. Read relevant files to understand the current implementation
    4. Plan your fix/feature implementation

    PHASE 3: DEVELOPMENT
    1. Create a new branch: git checkout -b fix-issue-{ISSUE_NUMBER}
    2. Make the necessary code changes
    3. Ensure your changes follow the project's coding style
    4. Add/update tests if needed

    PHASE 4: VERIFICATION
    1. Run the test suite using run_tests or run_python
    2. If tests fail, debug and fix until ALL tests pass
    3. Verify the specific issue is resolved

    PHASE 5: COMMIT & PUSH
    1. Stage your changes: git add <files>
    2. Commit with a descriptive message: git commit -m "Fix #issue_number: description"
    3. Push to GitHub: git push -u origin fix-issue-{ISSUE_NUMBER}

    PHASE 6: PULL REQUEST
    1. Create a PR using: gh pr create --title "Fix #{ISSUE_NUMBER}: description" --body "Closes #{ISSUE_NUMBER}\\n\\nDescription of fix..."
    2. Include:
       - Summary of changes
       - Test results
       - Screenshots if UI changes

    PHASE 7: DEPLOYMENT (if applicable)
    1. If the repo has deployment scripts, trigger deployment
    2. Monitor deployment status
    3. Verify the fix in production

    TOOLS YOU HAVE:
    - git_clone, git_status, git_branch, git_add, git_commit, git_push
    - gh_create_pr, gh_list_issues, gh_view_pr
    - read_file, write_file (to modify code)
    - run_tests, run_python (to verify fixes)
    - search_codebase (to find relevant code)

    IMPORTANT RULES:
    - DO NOT STOP until tests pass
    - DO NOT create PR if tests are failing
    - DO commit after EVERY successful test run
    - DO write clear, descriptive commit messages
    - DO include "Closes #{ISSUE_NUMBER}" in PR description

    SUCCESS CRITERIA:
    ✓ All tests passing
    ✓ Issue requirements met
    ✓ PR created with clear description
    ✓ Code follows project standards

    BEGIN AUTONOMOUS WORKFLOW NOW.
    """

    print("\n" + "="*70)
    print("STARTING AUTONOMOUS REPO AGENT")
    print("="*70)
    print(f"Target Repository: {REPO_URL}")
    print(f"Issue to Fix: #{ISSUE_NUMBER}")
    print("\n🤖 Agent is now autonomous - it will:")
    print("   • Clone repo")
    print("   • Read issue")
    print("   • Fix the bug")
    print("   • Run tests")
    print("   • Create PR")
    print("   • Deploy (if configured)")
    print("\n" + "-"*70)

    agent = FDEAgent(cwm_url=settings.CWM_URL)

    start_time = time.time()
    result = agent.run_streaming(mission, print_output=True)
    elapsed = time.time() - start_time

    print("\n" + "="*70)
    print(f"AUTONOMOUS WORKFLOW COMPLETE (took {elapsed:.1f}s)")
    print("="*70)
    print(result['final_answer'])

    # Show what the agent accomplished
    print("\n" + "="*70)
    print("VERIFICATION")
    print("="*70)

    import subprocess

    # Check if branch was created
    try:
        result = subprocess.run(
            ["git", "branch", "--list", f"fix-issue-{ISSUE_NUMBER}"],
            capture_output=True,
            text=True,
            cwd="/tmp/repo_workspace"
        )
        if result.stdout.strip():
            print(f"✅ Branch created: fix-issue-{ISSUE_NUMBER}")
        else:
            print(f"⚠️  Branch not found")
    except Exception as e:
        print(f"Could not verify branch: {e}")

    # Check if tests passed
    try:
        result = subprocess.run(
            ["python3", "-m", "pytest", "-v"],
            capture_output=True,
            text=True,
            cwd="/tmp/repo_workspace",
            timeout=60
        )
        if result.returncode == 0:
            print("✅ All tests passing")
        else:
            print("⚠️  Some tests failing")
            print(result.stdout[-500:])  # Show last 500 chars
    except Exception as e:
        print(f"Could not verify tests: {e}")

    # Check for PR
    try:
        result = subprocess.run(
            ["gh", "pr", "list", "--head", f"fix-issue-{ISSUE_NUMBER}"],
            capture_output=True,
            text=True,
            cwd="/tmp/repo_workspace"
        )
        if result.stdout.strip():
            print("✅ Pull Request created")
            print(result.stdout)
        else:
            print("⚠️  No PR found (might need GITHUB_TOKEN)")
    except Exception as e:
        print(f"Could not verify PR: {e}")


def demo_autonomous_feature_development():
    """
    Scenario: Agent builds a new feature from scratch.
    """

    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║     AUTONOMOUS FEATURE DEVELOPMENT                            ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║                                                               ║
    ║  Task: Build a new API endpoint from specification           ║
    ║                                                               ║
    ║  The Agent Will:                                              ║
    ║    1. Create feature branch                                   ║
    ║    2. Write the API endpoint code                             ║
    ║    3. Write comprehensive tests                               ║
    ║    4. Ensure tests pass                                       ║
    ║    5. Commit and push                                         ║
    ║    6. Create PR with documentation                            ║
    ║    7. Auto-deploy to staging                                  ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

    REPO_URL = os.getenv("TARGET_REPO", "https://github.com/yourusername/your-api")

    mission = """
    You are building a new feature: Add a /api/users/search endpoint

    REQUIREMENTS:
    - GET /api/users/search?q=<query>
    - Search users by name or email
    - Return paginated results (10 per page)
    - Include total count
    - Add proper error handling
    - Write tests for:
      * Valid search
      * Empty results
      * Invalid parameters
      * Pagination

    WORKFLOW:
    1. Clone repo to /tmp/feature_workspace
    2. Create branch: feature/user-search-endpoint
    3. Implement the endpoint in the appropriate file
    4. Write comprehensive tests
    5. Run tests until all pass
    6. Commit: "Add user search endpoint with pagination"
    7. Push and create PR

    DO NOT STOP until tests pass and PR is created.
    """

    agent = FDEAgent(cwm_url=settings.CWM_URL)
    result = agent.run_streaming(mission, print_output=True)

    print("\n" + "="*70)
    print("FEATURE DEVELOPMENT COMPLETE")
    print("="*70)
    print(result['final_answer'])


if __name__ == "__main__":
    import sys

    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║          GIMIL AUTONOMOUS REPO AGENT                          ║
    ║                                                               ║
    ║  Select a demo:                                               ║
    ║    1. Fix GitHub Issue (clone → fix → test → PR)             ║
    ║    2. Build New Feature (branch → code → test → PR)          ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

    choice = input("Enter choice (1 or 2, or press Enter for 1): ").strip() or "1"

    if choice == "1":
        demo_fix_github_issue()
    elif choice == "2":
        demo_autonomous_feature_development()
    else:
        print("Invalid choice")
        sys.exit(1)
