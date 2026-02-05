#!/usr/bin/env python3
"""
Simple autonomous open source contributor - shorter prompt for faster response.
"""

import os
import time
from src.core.agent import FDEAgent
from src.core.config import settings


def run():
    print("Starting Autonomous Open Source Contributor...")
    print("=" * 60)

    mission = """
Find a "good first issue" on GitHub, fix it, and create a PR.

STEPS:
1. Search: curl_command to search GitHub API for good-first-issue
2. Pick a simple issue (typo fix, docs, simple bug)
3. FORK the repo using gh_fork(repo_url, "/tmp/oss_contrib") - this clones your fork
4. Create a new branch with git_branch
5. Make the fix
6. git_add, git_commit the changes
7. git_push to your fork
8. gh_create_pr to open PR against the original repo

IMPORTANT: You must use gh_fork before pushing - you cannot push to repos you don't own.

Start by searching GitHub now.
"""

    agent = FDEAgent(cwm_url=settings.CWM_URL)

    start = time.time()
    result = agent.run_streaming(mission, print_output=True)
    elapsed = time.time() - start

    print("\n" + "=" * 60)
    print(f"Done in {elapsed:.1f}s")
    print(result['final_answer'])


if __name__ == "__main__":
    run()
