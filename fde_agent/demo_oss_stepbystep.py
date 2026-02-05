#!/usr/bin/env python3
"""
Step-by-step open source contribution - explicit instructions.
"""

import os
import time
from src.core.agent import FDEAgent
from src.core.config import settings


def run():
    print("Starting Step-by-Step Open Source Contributor...")
    print("=" * 60)

    # Very explicit, step-by-step mission
    mission = """
Your task: Clone github.com/aleparreira/kuramei, add a README section, and commit.

Step 1: Clone the repo
git_clone("https://github.com/aleparreira/kuramei", "/tmp/kuramei_fix")

Step 2: Read the current README
read_file("/tmp/kuramei_fix/README.md")

Step 3: Add a "Local Development" section to README with basic setup instructions

Step 4: Write the updated README
write_file with the new content

Step 5: Commit the change
git_add("/tmp/kuramei_fix", ["README.md"])
git_commit("/tmp/kuramei_fix", "docs: add local development section to README")

Do Step 1 NOW. Clone the repository.
"""

    agent = FDEAgent(cwm_url=settings.CWM_URL)

    start = time.time()
    result = agent.run_streaming(mission, print_output=True)
    elapsed = time.time() - start

    print("\n" + "=" * 60)
    print(f"Done in {elapsed:.1f}s")
    print("Final answer:")
    print(result['final_answer'])

    # Verify
    if os.path.exists("/tmp/kuramei_fix"):
        import subprocess
        print("\n" + "=" * 60)
        print("Verification:")
        r = subprocess.run(["git", "log", "--oneline", "-3"],
                          capture_output=True, text=True,
                          cwd="/tmp/kuramei_fix")
        print(r.stdout)


if __name__ == "__main__":
    run()
