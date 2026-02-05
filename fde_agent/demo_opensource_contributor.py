#!/usr/bin/env python3
"""
GIMIL AUTONOMOUS OPEN SOURCE CONTRIBUTOR

This agent autonomously:
1. Searches GitHub for "good first issue" labeled issues
2. Picks one it can fix
3. Clones the repo, reads the issue
4. Fixes the bug/implements the feature
5. Runs tests
6. Creates a Pull Request

Full autonomy - the agent decides everything.
"""

import os
import time
from src.core.agent import FDEAgent
from src.core.config import settings


def run_autonomous_contributor():
    """
    Let the agent find and fix an open source issue completely autonomously.
    """

    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║     GIMIL AUTONOMOUS OPEN SOURCE CONTRIBUTOR                  ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║                                                               ║
    ║  The agent will AUTONOMOUSLY:                                 ║
    ║                                                               ║
    ║    1. Search GitHub for beginner-friendly issues              ║
    ║    2. Pick an issue it can realistically fix                  ║
    ║    3. Clone the repository                                    ║
    ║    4. Understand the codebase                                 ║
    ║    5. Implement the fix                                       ║
    ║    6. Run tests to verify                                     ║
    ║    7. Create a Pull Request                                   ║
    ║                                                               ║
    ║  YOU decide nothing - the agent is fully autonomous.          ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)

    github_token = os.getenv("GITHUB_TOKEN", settings.GITHUB_TOKEN)

    if not github_token:
        print("⚠️  WARNING: GITHUB_TOKEN not set!")
        print("   The agent can search and fix, but cannot push or create PRs.")
        print("   Set GITHUB_TOKEN in .env to enable full workflow.\n")

    mission = """
    You are an autonomous open source contributor agent. Your mission is to make a real contribution to an open source project.

    PHASE 1: FIND A PROJECT AND ISSUE

    Use the curl_command tool to search GitHub for good first issues:

    curl -s "https://api.github.com/search/issues?q=label:good-first-issue+state:open+language:python&sort=created&order=desc&per_page=20"

    Look for issues that are:
    - Recently created (more likely to be unassigned)
    - In Python projects (you're good at Python)
    - Simple enough to fix (documentation, typos, simple bugs, adding tests)
    - NOT already being worked on (check comments)

    Pick ONE issue that you are confident you can fix. Prefer:
    - Documentation improvements
    - Adding type hints
    - Simple bug fixes
    - Adding missing tests
    - Fixing typos in code/docs

    PHASE 2: CLONE AND UNDERSTAND

    1. Clone the repository to /tmp/opensource_contribution
    2. Read the issue details carefully
    3. Explore the codebase structure
    4. Find the files that need to be modified
    5. Understand the project's contribution guidelines (look for CONTRIBUTING.md)

    PHASE 3: IMPLEMENT THE FIX

    1. Create a new branch: git checkout -b fix-issue-<number>
    2. Make the necessary changes
    3. Follow the project's coding style
    4. Keep changes minimal and focused

    PHASE 4: VERIFY

    1. Run the project's tests if they exist
    2. Verify your changes don't break anything
    3. If tests fail, debug and fix

    PHASE 5: COMMIT AND PUSH

    1. Stage your changes
    2. Write a clear commit message that references the issue
    3. Push to your fork (if you have push access) or prepare the patch

    PHASE 6: CREATE PULL REQUEST

    Create a PR with:
    - Clear title: "Fix #<issue>: <short description>"
    - Body explaining:
      * What the issue was
      * How you fixed it
      * Any testing you did
    - Reference "Closes #<issue>" to auto-close the issue

    TOOLS AVAILABLE:
    - curl_command: Search GitHub API, fetch issue details
    - git_clone: Clone repositories
    - git_branch, git_add, git_commit, git_push: Git operations
    - gh_create_pr: Create pull requests
    - read_file, write_file: Read and modify code
    - search_codebase: Find relevant code
    - run_tests, run_python: Verify fixes

    RULES:
    - Pick an issue you can ACTUALLY fix - be realistic
    - Do NOT pick issues that require deep domain knowledge
    - Do NOT pick issues in huge codebases if you're not sure
    - Prefer small, well-scoped issues
    - If you can't fix it, explain why and try a different issue
    - Quality over speed - make sure your fix is correct

    SUCCESS CRITERIA:
    ✓ Found a suitable issue
    ✓ Fixed the issue correctly
    ✓ Tests pass (if applicable)
    ✓ Created a proper PR (or prepared the patch)

    START NOW. Search GitHub, pick an issue, and fix it.
    """

    print("\n" + "="*70)
    print("STARTING AUTONOMOUS OPEN SOURCE CONTRIBUTOR")
    print("="*70)
    print("\n🤖 The agent is now fully autonomous.")
    print("   Watch as it finds a project, picks an issue, and creates a PR.\n")
    print("-"*70 + "\n")

    agent = FDEAgent(cwm_url=settings.CWM_URL)

    start_time = time.time()
    result = agent.run_streaming(mission, print_output=True)
    elapsed = time.time() - start_time

    print("\n" + "="*70)
    print(f"AUTONOMOUS CONTRIBUTION COMPLETE (took {elapsed:.1f}s)")
    print("="*70)
    print("\n📋 FINAL REPORT:")
    print("-"*70)
    print(result['final_answer'])

    # Verification
    print("\n" + "="*70)
    print("VERIFICATION")
    print("="*70)

    import subprocess

    workspace = "/tmp/opensource_contribution"

    if os.path.exists(workspace):
        # Check what repo was cloned
        try:
            result = subprocess.run(
                ["git", "remote", "-v"],
                capture_output=True,
                text=True,
                cwd=workspace
            )
            if result.stdout:
                print(f"✅ Repository cloned:")
                print(f"   {result.stdout.split()[1]}")
        except Exception as e:
            print(f"Could not verify repo: {e}")

        # Check current branch
        try:
            result = subprocess.run(
                ["git", "branch", "--show-current"],
                capture_output=True,
                text=True,
                cwd=workspace
            )
            if result.stdout.strip():
                branch = result.stdout.strip()
                if branch != "main" and branch != "master":
                    print(f"✅ Working on branch: {branch}")
                else:
                    print(f"⚠️  Still on main branch (no feature branch created)")
        except Exception as e:
            print(f"Could not verify branch: {e}")

        # Check for commits
        try:
            result = subprocess.run(
                ["git", "log", "--oneline", "-3"],
                capture_output=True,
                text=True,
                cwd=workspace
            )
            if result.stdout:
                print(f"✅ Recent commits:")
                for line in result.stdout.strip().split('\n')[:3]:
                    print(f"   {line}")
        except Exception as e:
            print(f"Could not verify commits: {e}")
    else:
        print("⚠️  Workspace not found at /tmp/opensource_contribution")


if __name__ == "__main__":
    run_autonomous_contributor()
