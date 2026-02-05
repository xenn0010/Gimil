"""
FDE Agent SDK - Embeddable autonomous coding agent

Usage:
    from fde_agent.sdk import Agent, Mission

    # Simple usage
    agent = Agent()
    result = agent.run("Fix the bug in main.py")

    # With configuration
    agent = Agent(cwm_url="http://your-server:8080")
    result = agent.run("Add unit tests", stream=True)

    # Async
    job = agent.submit("Refactor the codebase")
    status = agent.status(job.id)
    result = agent.wait(job.id)
"""

from .agent import Agent, AgentConfig
from .mission import Mission, MissionResult, MissionStatus
from .client import FDEClient

__version__ = "1.0.0"
__all__ = [
    "Agent",
    "AgentConfig",
    "Mission",
    "MissionResult",
    "MissionStatus",
    "FDEClient",
]
