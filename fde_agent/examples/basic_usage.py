#!/usr/bin/env python3
"""
Basic usage examples for the FDE Agent SDK
"""

import sys
sys.path.insert(0, '..')

from sdk import Agent, Mission


def example_simple_run():
    """Simple synchronous execution"""
    print("=" * 60)
    print("Example 1: Simple Run")
    print("=" * 60)

    agent = Agent()
    result = agent.run("List the files in /tmp and describe what you see")

    print(f"Status: {result.status}")
    print(f"Duration: {result.duration_seconds:.1f}s")
    print(f"Result: {result.result}")


def example_with_streaming():
    """Run with real-time output"""
    print("\n" + "=" * 60)
    print("Example 2: Streaming Output")
    print("=" * 60)

    agent = Agent()
    result = agent.run(
        "Create a simple Python function that calculates fibonacci numbers",
        stream=True  # Prints logs as they happen
    )

    print(f"\nFinal Status: {result.status}")


def example_async_execution():
    """Async (non-blocking) execution"""
    print("\n" + "=" * 60)
    print("Example 3: Async Execution")
    print("=" * 60)

    agent = Agent()

    # Submit job (returns immediately)
    job_id = agent.submit("Count the lines in all Python files in /tmp")
    print(f"Submitted job: {job_id}")

    # Check status
    print(f"Status: {agent.status(job_id)}")

    # Wait for completion
    result = agent.wait(job_id)
    print(f"Result: {result.result}")


def example_with_mission_object():
    """Using Mission objects for more control"""
    print("\n" + "=" * 60)
    print("Example 4: Mission Objects")
    print("=" * 60)

    # Create a mission with callbacks
    mission = Mission(
        objective="Read the file at {path} and summarize its contents",
        params={"path": "/etc/hosts"},
        on_complete=lambda r: print(f"Mission completed: {r.result[:100]}..."),
        on_error=lambda r: print(f"Mission failed: {r.error}")
    )

    agent = Agent()
    result = agent.run(mission)

    print(f"Duration: {result.duration_seconds:.1f}s")


def example_predefined_missions():
    """Using pre-built mission templates"""
    print("\n" + "=" * 60)
    print("Example 5: Pre-defined Missions")
    print("=" * 60)

    agent = Agent()

    # Code review mission
    # result = agent.review("/path/to/your/repo")

    # Add tests mission
    # result = agent.add_tests("/path/to/your/file.py")

    # Fix a specific bug
    result = agent.run(Mission.fix_bug(
        description="The function returns None instead of an empty list",
        repo_path="/tmp"
    ))

    print(f"Status: {result.status}")


def example_custom_config():
    """Using custom configuration"""
    print("\n" + "=" * 60)
    print("Example 6: Custom Configuration")
    print("=" * 60)

    from sdk.agent import AgentConfig

    config = AgentConfig(
        cwm_url="http://165.245.133.196:8080",  # Your CWM server
        timeout=300.0,  # 5 minute timeout
        max_tokens=4096,
        temperature=0.0,  # Deterministic
        minimal_tools=False  # Use all tools
    )

    agent = Agent(config=config)
    result = agent.run("What tools do you have available?")
    print(result.result)


def example_context_manager():
    """Using agent as context manager"""
    print("\n" + "=" * 60)
    print("Example 7: Context Manager")
    print("=" * 60)

    with Agent() as agent:
        result = agent.run("Say hello")
        print(result.result)
    # Resources automatically cleaned up


if __name__ == "__main__":
    # Run whichever examples you want
    example_simple_run()
    # example_with_streaming()
    # example_async_execution()
    # example_with_mission_object()
    # example_predefined_missions()
    # example_custom_config()
    # example_context_manager()
