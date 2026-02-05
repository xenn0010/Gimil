"""
FDE Client - HTTP client for the FDE Agent API

Use this when you want to connect to a remote FDE Agent API server
instead of running the agent locally.
"""

import time
from typing import Optional, Dict, Any, List, Iterator
from dataclasses import dataclass
import httpx

from .mission import Mission, MissionResult, MissionStatus


@dataclass
class FDEClientConfig:
    """Configuration for the FDE API client"""
    base_url: str = "http://localhost:8000"
    timeout: float = 600.0
    api_key: Optional[str] = None


class FDEClient:
    """
    HTTP Client for the FDE Agent API.

    Use this to connect to a remote FDE Agent server.

    Example:
        from fde_agent.sdk import FDEClient

        # Connect to API
        client = FDEClient("http://your-server:8000")

        # Sync execution
        result = client.run("Fix the bug")

        # Async execution
        job_id = client.submit("Review the code")
        result = client.wait(job_id)

        # Stream
        for event in client.stream("Refactor"):
            print(event)
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        api_key: Optional[str] = None,
        timeout: float = 600.0
    ):
        self.config = FDEClientConfig(
            base_url=base_url.rstrip("/"),
            api_key=api_key,
            timeout=timeout
        )
        self._client = httpx.Client(timeout=timeout)

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        return headers

    def health(self) -> Dict[str, Any]:
        """Check API health"""
        resp = self._client.get(
            f"{self.config.base_url}/health",
            headers=self._headers()
        )
        resp.raise_for_status()
        return resp.json()

    def run(
        self,
        mission: str | Mission,
        metadata: Optional[Dict[str, Any]] = None
    ) -> MissionResult:
        """
        Run a mission synchronously (blocking).

        Args:
            mission: Mission string or Mission object
            metadata: Optional metadata to include

        Returns:
            MissionResult
        """
        if isinstance(mission, Mission):
            objective = mission.objective
            metadata = {**(metadata or {}), **mission.metadata}
        else:
            objective = mission

        resp = self._client.post(
            f"{self.config.base_url}/run",
            headers=self._headers(),
            json={
                "mission": objective,
                "metadata": metadata or {},
                "timeout": int(self.config.timeout)
            }
        )
        resp.raise_for_status()
        data = resp.json()

        return MissionResult(
            mission_id=data["job_id"],
            status=MissionStatus(data["status"]),
            result=data.get("result"),
            logs=data.get("logs", []),
            error=data.get("error"),
            duration_seconds=data.get("duration_seconds", 0),
            metadata=data.get("metadata", {})
        )

    def submit(
        self,
        mission: str | Mission,
        webhook_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Submit a mission for async execution.

        Args:
            mission: Mission string or Mission object
            webhook_url: URL to POST results when complete
            metadata: Optional metadata to include

        Returns:
            job_id
        """
        if isinstance(mission, Mission):
            objective = mission.objective
            metadata = {**(metadata or {}), **mission.metadata}
        else:
            objective = mission

        resp = self._client.post(
            f"{self.config.base_url}/jobs",
            headers=self._headers(),
            json={
                "mission": objective,
                "webhook_url": webhook_url,
                "metadata": metadata or {},
                "timeout": int(self.config.timeout)
            }
        )
        resp.raise_for_status()
        return resp.json()["job_id"]

    def status(self, job_id: str) -> MissionStatus:
        """Get the status of an async job"""
        resp = self._client.get(
            f"{self.config.base_url}/jobs/{job_id}",
            headers=self._headers()
        )
        resp.raise_for_status()
        return MissionStatus(resp.json()["status"])

    def result(self, job_id: str) -> MissionResult:
        """Get the full result of a job"""
        resp = self._client.get(
            f"{self.config.base_url}/jobs/{job_id}",
            headers=self._headers()
        )
        resp.raise_for_status()
        data = resp.json()

        return MissionResult(
            mission_id=data["job_id"],
            status=MissionStatus(data["status"]),
            result=data.get("result"),
            logs=data.get("logs", []),
            error=data.get("error"),
            duration_seconds=data.get("duration_seconds", 0),
            metadata=data.get("metadata", {})
        )

    def wait(
        self,
        job_id: str,
        poll_interval: float = 2.0,
        timeout: Optional[float] = None
    ) -> MissionResult:
        """
        Wait for an async job to complete.

        Args:
            job_id: The job ID from submit()
            poll_interval: Seconds between status checks
            timeout: Max seconds to wait (None = forever)

        Returns:
            MissionResult
        """
        start = time.time()
        while True:
            result = self.result(job_id)
            if result.status in [MissionStatus.COMPLETED, MissionStatus.FAILED, MissionStatus.CANCELLED]:
                return result

            if timeout and (time.time() - start) > timeout:
                raise TimeoutError(f"Job {job_id} did not complete within {timeout}s")

            time.sleep(poll_interval)

    def cancel(self, job_id: str) -> bool:
        """Cancel an async job"""
        try:
            resp = self._client.delete(
                f"{self.config.base_url}/jobs/{job_id}",
                headers=self._headers()
            )
            resp.raise_for_status()
            return True
        except httpx.HTTPStatusError:
            return False

    def list_jobs(
        self,
        status: Optional[MissionStatus] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List all jobs"""
        params = {"limit": limit}
        if status:
            params["status"] = status.value

        resp = self._client.get(
            f"{self.config.base_url}/jobs",
            headers=self._headers(),
            params=params
        )
        resp.raise_for_status()
        return resp.json()

    def stream(self, mission: str | Mission) -> Iterator[Dict[str, Any]]:
        """
        Stream mission execution via SSE.

        Args:
            mission: Mission string or Mission object

        Yields:
            Event dictionaries with 'event' and 'data' keys
        """
        if isinstance(mission, Mission):
            objective = mission.objective
        else:
            objective = mission

        with self._client.stream(
            "POST",
            f"{self.config.base_url}/stream",
            headers=self._headers(),
            json={"mission": objective}
        ) as resp:
            for line in resp.iter_lines():
                if line.startswith("data: "):
                    try:
                        import json
                        data = json.loads(line[6:].replace("'", '"'))
                        yield data
                    except:
                        yield {"event": "raw", "data": line[6:]}

    def templates(self) -> Dict[str, Dict[str, str]]:
        """List available mission templates"""
        resp = self._client.get(
            f"{self.config.base_url}/templates",
            headers=self._headers()
        )
        resp.raise_for_status()
        return resp.json()

    def run_template(
        self,
        template_name: str,
        params: Optional[Dict[str, str]] = None,
        webhook_url: Optional[str] = None
    ) -> str:
        """
        Run a predefined mission template.

        Args:
            template_name: Name of the template
            params: Parameters to fill in the template
            webhook_url: URL to POST results when complete

        Returns:
            job_id
        """
        url = f"{self.config.base_url}/templates/{template_name}"
        if params:
            url += "?" + "&".join(f"{k}={v}" for k, v in params.items())

        resp = self._client.post(
            url,
            headers=self._headers(),
            json={"webhook_url": webhook_url} if webhook_url else None
        )
        resp.raise_for_status()
        return resp.json()["job_id"]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._client.close()
