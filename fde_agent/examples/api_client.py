#!/usr/bin/env python3
"""
Examples using the FDE API client (remote server)
"""

import sys
sys.path.insert(0, '..')

from sdk import FDEClient, Mission


def example_basic_client():
    """Connect to remote API and run missions"""
    print("=" * 60)
    print("Example 1: Basic API Client")
    print("=" * 60)

    # Connect to the API server
    client = FDEClient("http://localhost:8000")

    # Check health
    health = client.health()
    print(f"API Status: {health['status']}")
    print(f"CWM Status: {health['cwm_status']}")

    # Run a mission
    result = client.run("List files in /tmp")
    print(f"Result: {result.result}")


def example_async_with_polling():
    """Submit job and poll for status"""
    print("\n" + "=" * 60)
    print("Example 2: Async with Polling")
    print("=" * 60)

    client = FDEClient("http://localhost:8000")

    # Submit job
    job_id = client.submit("Find Python files with TODO comments")
    print(f"Job ID: {job_id}")

    # Poll for status
    import time
    while True:
        status = client.status(job_id)
        print(f"Status: {status}")

        if status.value in ["completed", "failed"]:
            break
        time.sleep(2)

    # Get result
    result = client.result(job_id)
    print(f"Result: {result.result}")


def example_with_webhook():
    """Submit job with webhook callback"""
    print("\n" + "=" * 60)
    print("Example 3: Webhook Callback")
    print("=" * 60)

    client = FDEClient("http://localhost:8000")

    # Submit with webhook - your server will receive POST when done
    job_id = client.submit(
        "Analyze the codebase structure",
        webhook_url="https://your-app.com/webhook/fde-callback"
    )
    print(f"Job submitted: {job_id}")
    print("Your webhook will be called when complete")


def example_streaming():
    """Stream events via SSE"""
    print("\n" + "=" * 60)
    print("Example 4: Streaming Events")
    print("=" * 60)

    client = FDEClient("http://localhost:8000")

    print("Streaming mission execution...")
    for event in client.stream("Create a hello world script"):
        event_type = event.get("event", "unknown")
        data = event.get("data", event.get("result", ""))
        print(f"[{event_type}] {data[:100]}...")

        if event_type == "done":
            break


def example_templates():
    """Use predefined templates"""
    print("\n" + "=" * 60)
    print("Example 5: Mission Templates")
    print("=" * 60)

    client = FDEClient("http://localhost:8000")

    # List available templates
    templates = client.templates()
    print("Available templates:")
    for name, info in templates.items():
        print(f"  - {name}: {info['description']}")

    # Run a template
    job_id = client.run_template(
        "code-review",
        params={"repo_path": "/tmp/my-project"}
    )
    print(f"Started code review job: {job_id}")


def example_integration_pattern():
    """Pattern for integrating into your application"""
    print("\n" + "=" * 60)
    print("Example 6: Integration Pattern")
    print("=" * 60)

    class MyApp:
        def __init__(self):
            self.fde = FDEClient("http://localhost:8000")

        def auto_fix_pr(self, pr_url: str):
            """Automatically analyze and fix issues in a PR"""
            mission = f"""
            Analyze the PR at {pr_url}:
            1. Check for code quality issues
            2. Look for potential bugs
            3. Suggest improvements
            4. If issues found, create fixes
            """
            return self.fde.run(mission)

        def review_commit(self, repo_path: str, commit_hash: str):
            """Review a specific commit"""
            mission = Mission(
                objective=f"Review commit {commit_hash} in {repo_path}",
                metadata={"type": "commit-review", "commit": commit_hash}
            )
            return self.fde.run(mission)

    # Usage
    # app = MyApp()
    # result = app.auto_fix_pr("https://github.com/owner/repo/pull/123")
    print("Integration pattern defined - customize for your needs")


if __name__ == "__main__":
    # Note: Start the API server first with:
    # cd /path/to/fde_agent && python -m uvicorn api:app --port 8000

    example_basic_client()
    # example_async_with_polling()
    # example_with_webhook()
    # example_streaming()
    # example_templates()
    # example_integration_pattern()
