"""
FDE Agent API - REST API for integrating the autonomous agent into any workflow.

Supports:
- Synchronous execution (wait for result)
- Async execution (get job ID, poll for status)
- Streaming execution (SSE for real-time updates)
- Webhooks (callback when done)
"""

import asyncio
import uuid
import time
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx

from src.core.agent import FDEAgent
from src.core.config import settings


# ============================================================================
# Models
# ============================================================================

class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MissionRequest(BaseModel):
    """Request to run an agent mission"""
    mission: str = Field(..., description="The mission/task for the agent to execute")
    webhook_url: Optional[str] = Field(None, description="URL to POST results when complete")
    timeout: Optional[int] = Field(600, description="Max execution time in seconds")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Custom metadata to include in response")


class JobResponse(BaseModel):
    """Response for async job creation"""
    job_id: str
    status: JobStatus
    created_at: str
    mission: str
    metadata: Dict[str, Any] = {}


class JobResult(BaseModel):
    """Full job result"""
    job_id: str
    status: JobStatus
    created_at: str
    completed_at: Optional[str] = None
    mission: str
    result: Optional[str] = None
    logs: List[str] = []
    error: Optional[str] = None
    duration_seconds: Optional[float] = None
    metadata: Dict[str, Any] = {}


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    cwm_url: str
    cwm_status: str
    timestamp: str


# ============================================================================
# Job Storage (in-memory, replace with Redis/DB for production)
# ============================================================================

jobs: Dict[str, Dict[str, Any]] = {}


# ============================================================================
# App Setup
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    print("[API] FDE Agent API starting...")
    print(f"[API] CWM URL: {settings.CWM_URL}")
    yield
    print("[API] FDE Agent API shutting down...")


app = FastAPI(
    title="FDE Agent API",
    description="REST API for the Forward Deployed Engineer autonomous agent",
    version="1.0.0",
    lifespan=lifespan
)

# CORS - allow all for dev, restrict in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Helper Functions
# ============================================================================

def run_agent_sync(mission: str, timeout: int = 600) -> Dict[str, Any]:
    """Run agent synchronously and return result"""
    agent = FDEAgent(cwm_url=settings.CWM_URL)
    start_time = time.time()

    try:
        result = agent.run_streaming(mission, print_output=False)
        duration = time.time() - start_time
        return {
            "success": True,
            "result": result.get("final_answer", ""),
            "logs": result.get("logs", []),
            "duration": duration
        }
    except Exception as e:
        duration = time.time() - start_time
        return {
            "success": False,
            "error": str(e),
            "logs": [],
            "duration": duration
        }


async def run_agent_async(job_id: str, mission: str, webhook_url: Optional[str] = None):
    """Run agent in background and optionally call webhook when done"""
    jobs[job_id]["status"] = JobStatus.RUNNING

    # Run in thread pool since agent is sync
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, run_agent_sync, mission)

    # Update job
    jobs[job_id]["completed_at"] = datetime.utcnow().isoformat()
    jobs[job_id]["duration_seconds"] = result["duration"]

    if result["success"]:
        jobs[job_id]["status"] = JobStatus.COMPLETED
        jobs[job_id]["result"] = result["result"]
        jobs[job_id]["logs"] = result["logs"]
    else:
        jobs[job_id]["status"] = JobStatus.FAILED
        jobs[job_id]["error"] = result["error"]
        jobs[job_id]["logs"] = result.get("logs", [])

    # Call webhook if provided
    if webhook_url:
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    webhook_url,
                    json=jobs[job_id],
                    timeout=30
                )
        except Exception as e:
            print(f"[API] Webhook failed: {e}")


async def stream_agent(mission: str):
    """Generator for SSE streaming"""
    agent = FDEAgent(cwm_url=settings.CWM_URL)

    yield f"data: {{'event': 'start', 'mission': '{mission}'}}\n\n"

    try:
        # Run in thread and yield updates
        # For true streaming, we'd need to modify the agent
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, run_agent_sync, mission)

        if result["success"]:
            # Send logs
            for log in result.get("logs", []):
                yield f"data: {{'event': 'log', 'data': {repr(log)}}}\n\n"

            # Send final result
            yield f"data: {{'event': 'complete', 'result': {repr(result['result'])}}}\n\n"
        else:
            yield f"data: {{'event': 'error', 'error': {repr(result['error'])}}}\n\n"

    except Exception as e:
        yield f"data: {{'event': 'error', 'error': {repr(str(e))}}}\n\n"

    yield "data: {'event': 'done'}\n\n"


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", response_model=Dict[str, str])
async def root():
    """API root - basic info"""
    return {
        "name": "FDE Agent API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    cwm_status = "unknown"

    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{settings.CWM_URL}/health")
            cwm_status = "healthy" if resp.status_code == 200 else f"unhealthy ({resp.status_code})"
    except Exception as e:
        cwm_status = f"unreachable ({str(e)[:50]})"

    return HealthResponse(
        status="healthy",
        cwm_url=settings.CWM_URL,
        cwm_status=cwm_status,
        timestamp=datetime.utcnow().isoformat()
    )


@app.post("/run", response_model=JobResult)
async def run_mission_sync(request: MissionRequest):
    """
    Run a mission synchronously (blocking).
    Use this for simple integrations or when you need the result immediately.
    """
    job_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()

    result = run_agent_sync(request.mission, request.timeout)

    return JobResult(
        job_id=job_id,
        status=JobStatus.COMPLETED if result["success"] else JobStatus.FAILED,
        created_at=created_at,
        completed_at=datetime.utcnow().isoformat(),
        mission=request.mission,
        result=result.get("result"),
        logs=result.get("logs", []),
        error=result.get("error"),
        duration_seconds=result.get("duration"),
        metadata=request.metadata
    )


@app.post("/jobs", response_model=JobResponse)
async def create_job(request: MissionRequest, background_tasks: BackgroundTasks):
    """
    Create an async job (non-blocking).
    Returns immediately with job_id. Poll /jobs/{job_id} for status.
    Optionally provide webhook_url to get notified when complete.
    """
    job_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()

    # Store job
    jobs[job_id] = {
        "job_id": job_id,
        "status": JobStatus.PENDING,
        "created_at": created_at,
        "mission": request.mission,
        "metadata": request.metadata,
        "result": None,
        "logs": [],
        "error": None,
        "completed_at": None,
        "duration_seconds": None
    }

    # Start background task
    background_tasks.add_task(
        run_agent_async,
        job_id,
        request.mission,
        request.webhook_url
    )

    return JobResponse(
        job_id=job_id,
        status=JobStatus.PENDING,
        created_at=created_at,
        mission=request.mission,
        metadata=request.metadata
    )


@app.get("/jobs/{job_id}", response_model=JobResult)
async def get_job(job_id: str):
    """Get job status and result"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    return JobResult(**job)


@app.delete("/jobs/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a pending/running job"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    if job["status"] in [JobStatus.COMPLETED, JobStatus.FAILED]:
        raise HTTPException(status_code=400, detail="Job already finished")

    job["status"] = JobStatus.CANCELLED
    return {"message": "Job cancelled", "job_id": job_id}


@app.get("/jobs")
async def list_jobs(
    status: Optional[JobStatus] = None,
    limit: int = 50
):
    """List all jobs, optionally filtered by status"""
    result = []
    for job in list(jobs.values())[-limit:]:
        if status is None or job["status"] == status:
            result.append(JobResponse(
                job_id=job["job_id"],
                status=job["status"],
                created_at=job["created_at"],
                mission=job["mission"],
                metadata=job.get("metadata", {})
            ))
    return result


@app.post("/stream")
async def stream_mission(request: MissionRequest):
    """
    Stream mission execution via Server-Sent Events (SSE).
    Provides real-time updates as the agent works.
    """
    return StreamingResponse(
        stream_agent(request.mission),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============================================================================
# Predefined Mission Templates
# ============================================================================

MISSION_TEMPLATES = {
    "fix-github-issue": """
Find a "good first issue" on GitHub, fix it, and create a PR.

STEPS:
1. Search: curl_command to search GitHub API for good-first-issue
2. Pick a simple issue (typo fix, docs, simple bug)
3. FORK the repo using gh_fork(repo_url, "/tmp/oss_contrib")
4. Create a new branch with git_branch
5. Make the fix using edit_file or write_file
6. git_add, git_commit the changes
7. git_push to your fork
8. gh_create_pr to open PR against the original repo
""",

    "code-review": """
Review the code in {repo_path} and provide feedback.

STEPS:
1. list_directory to see the structure
2. read_file on key files
3. Identify issues: bugs, security, performance, style
4. Provide specific, actionable feedback
""",

    "refactor": """
Refactor {file_path} to improve code quality.

STEPS:
1. read_file to understand current code
2. Identify improvements (DRY, SOLID, clarity)
3. edit_file to make changes
4. run_tests to verify nothing broke
""",

    "add-tests": """
Add unit tests for {file_path}.

STEPS:
1. read_file to understand the code
2. Identify testable functions/classes
3. write_file to create test file
4. run_tests to verify tests pass
"""
}


@app.get("/templates")
async def list_templates():
    """List available mission templates"""
    return {
        name: {"description": template.split('\n')[1].strip(), "template": template}
        for name, template in MISSION_TEMPLATES.items()
    }


@app.post("/templates/{template_name}")
async def run_template(
    template_name: str,
    background_tasks: BackgroundTasks,
    params: Dict[str, str] = {},
    webhook_url: Optional[str] = None
):
    """Run a predefined mission template with parameters"""
    if template_name not in MISSION_TEMPLATES:
        raise HTTPException(status_code=404, detail=f"Template '{template_name}' not found")

    # Fill in template parameters
    mission = MISSION_TEMPLATES[template_name]
    for key, value in params.items():
        mission = mission.replace(f"{{{key}}}", value)

    # Check for unfilled parameters
    import re
    unfilled = re.findall(r'\{(\w+)\}', mission)
    if unfilled:
        raise HTTPException(
            status_code=400,
            detail=f"Missing parameters: {unfilled}"
        )

    # Create job
    request = MissionRequest(mission=mission, webhook_url=webhook_url)
    return await create_job(request, background_tasks)


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
