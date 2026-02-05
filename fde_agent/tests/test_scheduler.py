"""
Tests for Workflow Scheduler
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.scheduler import (
    WorkflowScheduler,
    ScheduleConfig,
    ScheduledRun,
    get_scheduler,
)


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def scheduler():
    """Create a fresh scheduler instance for each test."""
    sched = WorkflowScheduler(db_url="sqlite:///:memory:")
    sched.start()
    yield sched
    sched.stop()


@pytest.fixture
def sample_executor():
    """Create a mock workflow executor."""
    async def executor(workflow_id: str):
        await asyncio.sleep(0.1)
        return {"status": "success", "workflow_id": workflow_id}
    return executor


# ============================================================================
# Tests: Schedule CRUD
# ============================================================================

def test_create_schedule(scheduler, sample_executor):
    """Test creating a new schedule."""
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_test",
        workflow_name="Test Workflow",
        cron_expression="0 9 * * *",
        executor=sample_executor
    )
    
    assert schedule_id.startswith("sched_")
    assert schedule_id in scheduler.schedules
    
    config = scheduler.get_schedule(schedule_id)
    assert config.workflow_id == "wf_test"
    assert config.cron_expression == "0 9 * * *"
    assert config.enabled is True


def test_create_schedule_invalid_cron(scheduler, sample_executor):
    """Test that invalid cron expression raises error."""
    with pytest.raises(ValueError):
        scheduler.create_schedule(
            workflow_id="wf_test",
            workflow_name="Test",
            cron_expression="invalid cron",
            executor=sample_executor
        )


def test_list_schedules(scheduler, sample_executor):
    """Test listing schedules."""
    # Create two schedules
    scheduler.create_schedule("wf_1", "Workflow 1", "0 9 * * *", sample_executor)
    scheduler.create_schedule("wf_2", "Workflow 2", "0 18 * * *", sample_executor)
    
    all_schedules = scheduler.list_schedules()
    assert len(all_schedules) == 2
    
    # Filter by workflow
    filtered = scheduler.list_schedules(workflow_id="wf_1")
    assert len(filtered) == 1
    assert filtered[0]["workflow_id"] == "wf_1"


def test_update_schedule(scheduler, sample_executor):
    """Test updating a schedule."""
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_test",
        workflow_name="Test",
        cron_expression="0 9 * * *",
        executor=sample_executor
    )
    
    # Update cron
    result = scheduler.update_schedule(schedule_id, cron_expression="0 10 * * *")
    assert result is True
    
    config = scheduler.get_schedule(schedule_id)
    assert config.cron_expression == "0 10 * * *"


def test_update_nonexistent_schedule(scheduler):
    """Test updating a schedule that doesn't exist."""
    result = scheduler.update_schedule("nonexistent", enabled=False)
    assert result is False


def test_delete_schedule(scheduler, sample_executor):
    """Test deleting a schedule."""
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_test",
        workflow_name="Test",
        cron_expression="0 9 * * *",
        executor=sample_executor
    )
    
    result = scheduler.delete_schedule(schedule_id)
    assert result is True
    assert schedule_id not in scheduler.schedules


def test_delete_nonexistent_schedule(scheduler):
    """Test deleting a schedule that doesn't exist."""
    result = scheduler.delete_schedule("nonexistent")
    assert result is False


# ============================================================================
# Tests: Schedule Behavior
# ============================================================================

def test_pause_resume_schedule(scheduler, sample_executor):
    """Test pausing and resuming a schedule."""
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_test",
        workflow_name="Test",
        cron_expression="0 9 * * *",
        executor=sample_executor
    )
    
    # Pause
    scheduler.update_schedule(schedule_id, enabled=False)
    config = scheduler.get_schedule(schedule_id)
    assert config.enabled is False
    
    # Resume
    scheduler.update_schedule(schedule_id, enabled=True)
    config = scheduler.get_schedule(schedule_id)
    assert config.enabled is True


def test_upcoming_runs(scheduler, sample_executor):
    """Test getting upcoming runs."""
    scheduler.create_schedule(
        workflow_id="wf_1",
        workflow_name="Soon",
        cron_expression="* * * * *",  # Every minute
        executor=sample_executor
    )
    
    upcoming = scheduler.get_upcoming_runs()
    assert len(upcoming) >= 1
    assert upcoming[0].workflow_id == "wf_1"
    assert upcoming[0].next_run > datetime.now()


# ============================================================================
# Tests: Workflow Execution
# ============================================================================

@pytest.mark.asyncio
async def test_workflow_execution(scheduler):
    """Test that a scheduled workflow actually executes."""
    executed = {"count": 0, "result": None}
    
    async def counting_executor(workflow_id: str):
        executed["count"] += 1
        executed["result"] = workflow_id
        return {"success": True}
    
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_exec_test",
        workflow_name="Execution Test",
        cron_expression="* * * * *",  # Every minute
        executor=counting_executor
    )
    
    # Manually trigger execution
    await scheduler._execute_scheduled_workflow(schedule_id, "wf_exec_test")
    
    assert executed["count"] == 1
    assert executed["result"] == "wf_exec_test"


@pytest.mark.asyncio
async def test_execution_creates_run_record(scheduler, sample_executor):
    """Test that execution creates a run record."""
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_run_test",
        workflow_name="Run Test",
        cron_expression="0 9 * * *",
        executor=sample_executor
    )
    
    # Execute
    await scheduler._execute_scheduled_workflow(schedule_id, "wf_run_test")
    
    # Check runs
    runs = scheduler.list_runs(workflow_id="wf_run_test")
    assert len(runs) == 1
    assert runs[0].status == "completed"
    assert runs[0].workflow_id == "wf_run_test"


@pytest.mark.asyncio
async def test_execution_handles_failure(scheduler):
    """Test that failed executions are recorded."""
    async def failing_executor(workflow_id: str):
        raise ValueError("Intentional test failure")
    
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_fail_test",
        workflow_name="Fail Test",
        cron_expression="0 9 * * *",
        executor=failing_executor,
        max_retries=0  # No retries for test
    )
    
    # Execute
    await scheduler._execute_scheduled_workflow(schedule_id, "wf_fail_test")
    
    # Check runs
    runs = scheduler.list_runs(workflow_id="wf_fail_test")
    assert len(runs) == 1
    assert runs[0].status == "failed"
    assert "Intentional test failure" in runs[0].error


@pytest.mark.asyncio
async def test_execution_timeout(scheduler):
    """Test that slow executions timeout."""
    async def slow_executor(workflow_id: str):
        await asyncio.sleep(10)  # 10 seconds
        return {"success": True}
    
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_timeout_test",
        workflow_name="Timeout Test",
        cron_expression="0 9 * * *",
        executor=slow_executor,
        timeout_seconds=1,  # 1 second timeout
        max_retries=0
    )
    
    # Execute
    await scheduler._execute_scheduled_workflow(schedule_id, "wf_timeout_test")
    
    # Check runs
    runs = scheduler.list_runs(workflow_id="wf_timeout_test")
    assert len(runs) == 1
    assert runs[0].status == "failed"
    assert "Timeout" in runs[0].error


# ============================================================================
# Tests: Notifications
# ============================================================================

@pytest.mark.asyncio
async def test_notifications_sent_on_complete(scheduler, sample_executor):
    """Test that notifications are sent when workflow completes."""
    notification_sent = {"email": False, "slack": False}
    
    async def mock_email_handler(run):
        notification_sent["email"] = True
    
    async def mock_slack_handler(run):
        notification_sent["slack"] = True
    
    scheduler.register_notification_handler("email", mock_email_handler)
    scheduler.register_notification_handler("slack", mock_slack_handler)
    
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_notify_test",
        workflow_name="Notify Test",
        cron_expression="0 9 * * *",
        executor=sample_executor,
        notify_on_complete=True,
        notify_channels=["email", "slack"]
    )
    
    # Execute
    await scheduler._execute_scheduled_workflow(schedule_id, "wf_notify_test")
    
    assert notification_sent["email"] is True
    assert notification_sent["slack"] is True


# ============================================================================
# Tests: Run History
# ============================================================================

@pytest.mark.asyncio
async def test_list_runs_filters(scheduler, sample_executor):
    """Test filtering runs by status."""
    async def success_executor(wf_id):
        return {"success": True}
    
    async def fail_executor(wf_id):
        raise Exception("Failed")
    
    # Create schedules
    sched1 = scheduler.create_schedule("wf_success", "Success", "0 9 * * *", success_executor)
    
    # Temporarily replace executor for fail test
    sched2 = scheduler.create_schedule("wf_fail", "Fail", "0 9 * * *", fail_executor, max_retries=0)
    
    # Execute both
    await scheduler._execute_scheduled_workflow(sched1, "wf_success")
    await scheduler._execute_scheduled_workflow(sched2, "wf_fail")
    
    # Filter by status
    completed = scheduler.list_runs(status="completed")
    failed = scheduler.list_runs(status="failed")
    
    assert len(completed) >= 1
    assert len(failed) >= 1
    assert all(r.status == "completed" for r in completed)
    assert all(r.status == "failed" for r in failed)


# ============================================================================
# Tests: Singleton
# ============================================================================

def test_get_scheduler_returns_singleton():
    """Test that get_scheduler returns the same instance."""
    sched1 = get_scheduler()
    sched2 = get_scheduler()
    assert sched1 is sched2


# ============================================================================
# Run Tests
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
