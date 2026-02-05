"""
Schedule API Endpoints
API routes for workflow scheduling functionality.
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

from .scheduler import get_scheduler, ScheduleConfig, ScheduledRun, UpcomingRun

router = APIRouter(prefix="/schedules", tags=["Schedules"])


# ============================================================================
# Request/Response Models
# ============================================================================

class CreateScheduleRequest(BaseModel):
    workflow_id: str
    workflow_name: str
    cron_expression: str = Field(..., description="Cron expression (e.g., '0 9 * * *' for 9am daily)")
    timezone: str = "UTC"
    notify_on_complete: bool = True
    notify_channels: List[str] = ["email"]
    
    class Config:
        json_schema_extra = {
            "example": {
                "workflow_id": "wf_12345",
                "workflow_name": "Daily Data Sync",
                "cron_expression": "0 9 * * *",
                "timezone": "America/New_York",
                "notify_on_complete": True,
                "notify_channels": ["email", "slack"]
            }
        }

class UpdateScheduleRequest(BaseModel):
    cron_expression: Optional[str] = None
    enabled: Optional[bool] = None
    notify_on_complete: Optional[bool] = None
    notify_channels: Optional[List[str]] = None

class ScheduleResponse(BaseModel):
    schedule_id: str
    workflow_id: str
    cron_expression: str
    enabled: bool
    next_run: Optional[str]
    created_at: str

class RunResponse(BaseModel):
    run_id: str
    workflow_id: str
    schedule_id: str
    status: str
    started_at: Optional[str]
    completed_at: Optional[str]
    duration_seconds: Optional[float]
    error: Optional[str]


# ============================================================================
# Endpoints
# ============================================================================

@router.post("", response_model=ScheduleResponse)
async def create_schedule(request: CreateScheduleRequest):
    """
    Create a new schedule for a workflow.
    
    The workflow will run automatically according to the cron expression.
    """
    scheduler = get_scheduler()
    
    # Define a placeholder executor (in production, this would look up the workflow)
    async def workflow_executor(workflow_id: str) -> Dict:
        # This would call the actual workflow engine
        from .workflow_engine import workflows, execute_workflow
        
        # Find workflow by ID
        for wf in workflows.values():
            if wf["id"] == workflow_id:
                # Execute it
                return {"status": "executed", "workflow": wf["name"]}
        
        return {"status": "workflow_not_found"}
    
    try:
        schedule_id = scheduler.create_schedule(
            workflow_id=request.workflow_id,
            workflow_name=request.workflow_name,
            cron_expression=request.cron_expression,
            executor=workflow_executor,
            notify_on_complete=request.notify_on_complete,
            notify_channels=request.notify_channels
        )
        
        # Get next run time
        job = scheduler.scheduler.get_job(schedule_id)
        next_run = job.next_run_time.isoformat() if job and job.next_run_time else None
        
        return ScheduleResponse(
            schedule_id=schedule_id,
            workflow_id=request.workflow_id,
            cron_expression=request.cron_expression,
            enabled=True,
            next_run=next_run,
            created_at=datetime.now().isoformat()
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", response_model=List[ScheduleResponse])
async def list_schedules(workflow_id: Optional[str] = None):
    """List all schedules, optionally filtered by workflow ID."""
    scheduler = get_scheduler()
    schedules = scheduler.list_schedules(workflow_id=workflow_id)
    
    return [
        ScheduleResponse(
            schedule_id=s["schedule_id"],
            workflow_id=s["workflow_id"],
            cron_expression=s["cron_expression"],
            enabled=s["enabled"],
            next_run=s["next_run"],
            created_at=datetime.now().isoformat()  # Would come from DB
        )
        for s in schedules
    ]


@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(schedule_id: str):
    """Get details of a specific schedule."""
    scheduler = get_scheduler()
    config = scheduler.get_schedule(schedule_id)
    
    if not config:
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    job = scheduler.scheduler.get_job(schedule_id)
    next_run = job.next_run_time.isoformat() if job and job.next_run_time else None
    
    return ScheduleResponse(
        schedule_id=schedule_id,
        workflow_id=config.workflow_id,
        cron_expression=config.cron_expression,
        enabled=config.enabled,
        next_run=next_run,
        created_at=datetime.now().isoformat()
    )


@router.patch("/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(schedule_id: str, request: UpdateScheduleRequest):
    """Update a schedule's configuration."""
    scheduler = get_scheduler()
    
    updates = request.model_dump(exclude_unset=True)
    if not scheduler.update_schedule(schedule_id, **updates):
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    return await get_schedule(schedule_id)


@router.delete("/{schedule_id}")
async def delete_schedule(schedule_id: str):
    """Delete a schedule."""
    scheduler = get_scheduler()
    
    if not scheduler.delete_schedule(schedule_id):
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    return {"message": "Schedule deleted", "schedule_id": schedule_id}


@router.post("/{schedule_id}/pause")
async def pause_schedule(schedule_id: str):
    """Pause a schedule (stop future runs)."""
    scheduler = get_scheduler()
    
    if not scheduler.update_schedule(schedule_id, enabled=False):
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    return {"message": "Schedule paused", "schedule_id": schedule_id}


@router.post("/{schedule_id}/resume")
async def resume_schedule(schedule_id: str):
    """Resume a paused schedule."""
    scheduler = get_scheduler()
    
    if not scheduler.update_schedule(schedule_id, enabled=True):
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    return {"message": "Schedule resumed", "schedule_id": schedule_id}


# ============================================================================
# Runs Endpoints
# ============================================================================

@router.get("/runs", response_model=List[RunResponse])
async def list_runs(
    workflow_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50
):
    """List workflow execution runs."""
    scheduler = get_scheduler()
    runs = scheduler.list_runs(workflow_id=workflow_id, status=status, limit=limit)
    
    return [
        RunResponse(
            run_id=r.run_id,
            workflow_id=r.workflow_id,
            schedule_id=r.schedule_id,
            status=r.status,
            started_at=r.started_at.isoformat() if r.started_at else None,
            completed_at=r.completed_at.isoformat() if r.completed_at else None,
            duration_seconds=(r.completed_at - r.started_at).total_seconds() if r.completed_at and r.started_at else None,
            error=r.error
        )
        for r in runs
    ]


@router.get("/runs/{run_id}", response_model=RunResponse)
async def get_run(run_id: str):
    """Get details of a specific run."""
    scheduler = get_scheduler()
    run = scheduler.get_run(run_id)
    
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    return RunResponse(
        run_id=run.run_id,
        workflow_id=run.workflow_id,
        schedule_id=run.schedule_id,
        status=run.status,
        started_at=run.started_at.isoformat() if run.started_at else None,
        completed_at=run.completed_at.isoformat() if run.completed_at else None,
        duration_seconds=(run.completed_at - run.started_at).total_seconds() if run.completed_at and run.started_at else None,
        error=run.error
    )


@router.get("/upcoming", response_model=List[UpcomingRun])
async def get_upcoming_runs(limit: int = 10):
    """Get the next scheduled runs across all workflows."""
    scheduler = get_scheduler()
    return scheduler.get_upcoming_runs(limit=limit)


# ============================================================================
# Cron Helper
# ============================================================================

@router.get("/cron/validate")
async def validate_cron(expression: str):
    """
    Validate a cron expression and show next run times.
    
    Examples:
    - "0 9 * * *" = Every day at 9am
    - "0 0 * * 0" = Every Sunday at midnight
    - "*/15 * * * *" = Every 15 minutes
    - "0 9 * * 1-5" = Weekdays at 9am
    """
    from apscheduler.triggers.cron import CronTrigger
    
    try:
        trigger = CronTrigger.from_crontab(expression)
        
        # Calculate next 5 run times
        next_runs = []
        current = datetime.now()
        for _ in range(5):
            next_run = trigger.get_next_fire_time(None, current)
            if next_run:
                next_runs.append(next_run.isoformat())
                current = next_run
        
        return {
            "valid": True,
            "expression": expression,
            "next_runs": next_runs,
            "human_readable": _cron_to_human(expression)
        }
        
    except ValueError as e:
        return {
            "valid": False,
            "expression": expression,
            "error": str(e)
        }


def _cron_to_human(expression: str) -> str:
    """Convert cron expression to human-readable format."""
    parts = expression.split()
    if len(parts) != 5:
        return expression
    
    minute, hour, day, month, weekday = parts
    
    # Simple patterns
    if expression == "* * * * *":
        return "Every minute"
    if expression == "0 * * * *":
        return "Every hour"
    if expression == "0 0 * * *":
        return "Every day at midnight"
    if minute == "0" and hour != "*" and day == "*" and month == "*" and weekday == "*":
        return f"Every day at {hour}:00"
    if minute == "0" and hour != "*" and weekday == "1-5":
        return f"Weekdays at {hour}:00"
    if minute.startswith("*/"):
        interval = minute[2:]
        return f"Every {interval} minutes"
    
    return expression
