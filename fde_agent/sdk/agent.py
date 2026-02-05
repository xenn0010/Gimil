"""
FDE Agent - Embeddable autonomous coding agent
"""

import uuid
import time
import threading
from typing import Optional, Dict, Any, List, Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, Future

from .mission import Mission, MissionResult, MissionStatus


@dataclass
class AgentConfig:
    """Configuration for the FDE Agent"""
    cwm_url: str = "http://165.245.133.196:8080"
    timeout: float = 600.0
    max_tokens: int = 4096
    temperature: float = 0.0
    max_concurrent_jobs: int = 5
    minimal_tools: bool = False


class Agent:
    """
    Embeddable FDE Agent for autonomous coding tasks.

    Example:
        from fde_agent.sdk import Agent, Mission

        # Initialize
        agent = Agent()

        # Simple run
        result = agent.run("List files in /tmp")

        # With mission object
        mission = Mission.code_review("/path/to/repo")
        result = agent.run(mission)

        # Async execution
        job_id = agent.submit("Fix the bug in main.py")
        result = agent.wait(job_id)

        # Streaming
        for log in agent.stream("Refactor utils.py"):
            print(log)
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        cwm_url: Optional[str] = None,
        **kwargs
    ):
        self.config = config or AgentConfig()
        if cwm_url:
            self.config.cwm_url = cwm_url
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)

        self._executor = ThreadPoolExecutor(max_workers=self.config.max_concurrent_jobs)
        self._jobs: Dict[str, Future] = {}
        self._results: Dict[str, MissionResult] = {}
        self._agent = None  # Lazy load

    def _get_agent(self):
        """Lazy load the FDE agent"""
        if self._agent is None:
            # Import here to avoid circular imports and allow embedding
            import sys
            import os
            # Add parent directory to path if needed
            sdk_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(sdk_dir)
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)

            from src.core.agent import FDEAgent
            self._agent = FDEAgent(
                cwm_url=self.config.cwm_url,
                minimal_tools=self.config.minimal_tools
            )
        return self._agent

    def run(
        self,
        mission: str | Mission,
        stream: bool = False,
        on_log: Optional[Callable[[str], None]] = None
    ) -> MissionResult:
        """
        Run a mission synchronously.

        Args:
            mission: Mission string or Mission object
            stream: If True, prints logs as they come
            on_log: Callback for each log entry

        Returns:
            MissionResult with the outcome
        """
        if isinstance(mission, str):
            mission = Mission(objective=mission)

        mission_id = str(uuid.uuid4())[:8]
        created_at = datetime.utcnow()
        start_time = time.time()

        # Get or use mission callbacks
        log_callback = on_log or mission.on_log
        if stream and not log_callback:
            log_callback = print

        try:
            agent = self._get_agent()
            result = agent.run_streaming(
                mission.objective,
                print_output=stream and not log_callback
            )

            duration = time.time() - start_time
            logs = result.get("logs", [])

            # Call log callbacks
            if log_callback:
                for log in logs:
                    log_callback(log)

            mission_result = MissionResult(
                mission_id=mission_id,
                status=MissionStatus.COMPLETED,
                result=result.get("final_answer", ""),
                logs=logs,
                duration_seconds=duration,
                created_at=created_at,
                completed_at=datetime.utcnow(),
                metadata=mission.metadata
            )

            if mission.on_complete:
                mission.on_complete(mission_result)

            return mission_result

        except Exception as e:
            duration = time.time() - start_time
            mission_result = MissionResult(
                mission_id=mission_id,
                status=MissionStatus.FAILED,
                error=str(e),
                duration_seconds=duration,
                created_at=created_at,
                completed_at=datetime.utcnow(),
                metadata=mission.metadata
            )

            if mission.on_error:
                mission.on_error(mission_result)

            return mission_result

    def submit(self, mission: str | Mission) -> str:
        """
        Submit a mission for async execution.

        Args:
            mission: Mission string or Mission object

        Returns:
            job_id to track the mission
        """
        if isinstance(mission, str):
            mission = Mission(objective=mission)

        job_id = str(uuid.uuid4())

        future = self._executor.submit(self.run, mission)
        self._jobs[job_id] = future

        return job_id

    def status(self, job_id: str) -> MissionStatus:
        """Get the status of an async job"""
        if job_id in self._results:
            return self._results[job_id].status

        if job_id not in self._jobs:
            raise ValueError(f"Unknown job_id: {job_id}")

        future = self._jobs[job_id]
        if future.done():
            try:
                result = future.result()
                self._results[job_id] = result
                return result.status
            except Exception:
                return MissionStatus.FAILED
        return MissionStatus.RUNNING

    def wait(self, job_id: str, timeout: Optional[float] = None) -> MissionResult:
        """
        Wait for an async job to complete.

        Args:
            job_id: The job ID from submit()
            timeout: Max seconds to wait (None = forever)

        Returns:
            MissionResult
        """
        if job_id in self._results:
            return self._results[job_id]

        if job_id not in self._jobs:
            raise ValueError(f"Unknown job_id: {job_id}")

        future = self._jobs[job_id]
        result = future.result(timeout=timeout)
        self._results[job_id] = result
        return result

    def cancel(self, job_id: str) -> bool:
        """Cancel an async job if still running"""
        if job_id not in self._jobs:
            return False

        future = self._jobs[job_id]
        return future.cancel()

    def stream(self, mission: str | Mission) -> Iterator[str]:
        """
        Stream mission execution, yielding log entries.

        Args:
            mission: Mission string or Mission object

        Yields:
            Log entries as they happen
        """
        if isinstance(mission, str):
            mission = Mission(objective=mission)

        logs_queue = []
        done = threading.Event()

        def capture_log(log: str):
            logs_queue.append(log)

        def run_mission():
            try:
                self.run(mission, on_log=capture_log)
            finally:
                done.set()

        thread = threading.Thread(target=run_mission)
        thread.start()

        while not done.is_set() or logs_queue:
            if logs_queue:
                yield logs_queue.pop(0)
            else:
                time.sleep(0.1)

        thread.join()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._executor.shutdown(wait=False)

    # Convenience methods for common missions

    def fix_issue(self, clone_dir: str = "/tmp/oss_contrib") -> MissionResult:
        """Find and fix a GitHub issue"""
        return self.run(Mission.fix_github_issue(clone_dir))

    def review(self, repo_path: str) -> MissionResult:
        """Review code in a repository"""
        return self.run(Mission.code_review(repo_path))

    def add_tests(self, file_path: str) -> MissionResult:
        """Add tests for a file"""
        return self.run(Mission.add_tests(file_path))

    def refactor(self, file_path: str, goal: str = "improve code quality") -> MissionResult:
        """Refactor a file"""
        return self.run(Mission.refactor(file_path, goal))

    def fix_bug(self, description: str, repo_path: str = ".") -> MissionResult:
        """Fix a specific bug"""
        return self.run(Mission.fix_bug(description, repo_path))
