"""
Workflow Scheduler Service
Enables scheduling workflows to run on cron schedules with notifications.
"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from pydantic import BaseModel, Field
import asyncio
import uuid
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("WorkflowScheduler")

# ============================================================================
# Models
# ============================================================================

class ScheduleConfig(BaseModel):
    """Configuration for a scheduled workflow."""
    workflow_id: str
    cron_expression: str = Field(..., description="Cron expression (e.g., '0 9 * * *' for 9am daily)")
    timezone: str = "UTC"
    enabled: bool = True
    notify_on_complete: bool = True
    notify_channels: List[str] = Field(default_factory=lambda: ["email"])
    max_retries: int = 3
    timeout_seconds: int = 3600

class ScheduledRun(BaseModel):
    """Record of a scheduled workflow execution."""
    run_id: str
    workflow_id: str
    schedule_id: str
    status: str  # pending, running, completed, failed
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    result: Optional[Dict[str, Any]]
    error: Optional[str]
    retry_count: int = 0

class UpcomingRun(BaseModel):
    """Preview of next scheduled run."""
    workflow_id: str
    workflow_name: str
    schedule_id: str
    next_run: datetime
    cron_expression: str


# ============================================================================
# Scheduler Service
# ============================================================================

class WorkflowScheduler:
    """
    Manages scheduled workflow execution with cron triggers.
    """
    
    def __init__(self, db_url: str = "sqlite:///./data/scheduler.db"):
        # Configure job stores
        jobstores = {
            'default': SQLAlchemyJobStore(url=db_url)
        }
        
        # Initialize scheduler
        self.scheduler = AsyncIOScheduler(
            jobstores=jobstores,
            job_defaults={
                'coalesce': True,  # Combine missed runs
                'max_instances': 1,  # Only one instance per job
                'misfire_grace_time': 60 * 60  # 1 hour grace period
            }
        )
        
        # In-memory stores (would be database in production)
        self.schedules: Dict[str, ScheduleConfig] = {}
        self.runs: Dict[str, ScheduledRun] = {}
        self.workflow_executors: Dict[str, Callable] = {}
        
        # Notification handlers
        self.notification_handlers: Dict[str, Callable] = {}
        
    def start(self):
        """Start the scheduler."""
        self.scheduler.start()
        logger.info("✅ Workflow Scheduler started")
        
    def stop(self):
        """Stop the scheduler."""
        self.scheduler.shutdown()
        logger.info("🛑 Workflow Scheduler stopped")
    
    # =========================================================================
    # Schedule Management
    # =========================================================================
    
    def create_schedule(
        self, 
        workflow_id: str, 
        workflow_name: str,
        cron_expression: str,
        executor: Callable,
        **kwargs
    ) -> str:
        """
        Create a new schedule for a workflow.
        
        Args:
            workflow_id: ID of the workflow to schedule
            workflow_name: Human-readable name
            cron_expression: Cron expression for timing
            executor: Async function to execute the workflow
            
        Returns:
            schedule_id: Unique identifier for this schedule
        """
        schedule_id = f"sched_{uuid.uuid4().hex[:8]}"
        
        # Parse cron expression
        try:
            trigger = CronTrigger.from_crontab(cron_expression)
        except ValueError as e:
            raise ValueError(f"Invalid cron expression: {e}")
        
        # Store config
        config = ScheduleConfig(
            workflow_id=workflow_id,
            cron_expression=cron_expression,
            **kwargs
        )
        self.schedules[schedule_id] = config
        self.workflow_executors[workflow_id] = executor
        
        # Add job to scheduler
        self.scheduler.add_job(
            self._execute_scheduled_workflow,
            trigger=trigger,
            id=schedule_id,
            name=f"Workflow: {workflow_name}",
            kwargs={
                "schedule_id": schedule_id,
                "workflow_id": workflow_id
            },
            replace_existing=True
        )
        
        logger.info(f"📅 Created schedule {schedule_id} for workflow {workflow_id}")
        logger.info(f"   Cron: {cron_expression}")
        logger.info(f"   Next run: {trigger.get_next_fire_time(None, datetime.now())}")
        
        return schedule_id
    
    def update_schedule(self, schedule_id: str, **updates) -> bool:
        """Update an existing schedule."""
        if schedule_id not in self.schedules:
            return False
            
        config = self.schedules[schedule_id]
        
        # Update cron if provided
        if "cron_expression" in updates:
            trigger = CronTrigger.from_crontab(updates["cron_expression"])
            self.scheduler.reschedule_job(schedule_id, trigger=trigger)
            config.cron_expression = updates["cron_expression"]
            
        # Update other fields
        for key, value in updates.items():
            if hasattr(config, key):
                setattr(config, key, value)
                
        # Handle enable/disable
        if "enabled" in updates:
            if updates["enabled"]:
                self.scheduler.resume_job(schedule_id)
            else:
                self.scheduler.pause_job(schedule_id)
                
        logger.info(f"📝 Updated schedule {schedule_id}")
        return True
    
    def delete_schedule(self, schedule_id: str) -> bool:
        """Delete a schedule."""
        if schedule_id not in self.schedules:
            return False
            
        self.scheduler.remove_job(schedule_id)
        del self.schedules[schedule_id]
        
        logger.info(f"🗑️ Deleted schedule {schedule_id}")
        return True
    
    def get_schedule(self, schedule_id: str) -> Optional[ScheduleConfig]:
        """Get schedule configuration."""
        return self.schedules.get(schedule_id)
    
    def list_schedules(self, workflow_id: Optional[str] = None) -> List[Dict]:
        """List all schedules, optionally filtered by workflow."""
        result = []
        
        for sched_id, config in self.schedules.items():
            if workflow_id and config.workflow_id != workflow_id:
                continue
                
            job = self.scheduler.get_job(sched_id)
            next_run = job.next_run_time if job else None
            
            result.append({
                "schedule_id": sched_id,
                "workflow_id": config.workflow_id,
                "cron_expression": config.cron_expression,
                "enabled": config.enabled,
                "next_run": next_run.isoformat() if next_run else None
            })
            
        return result
    
    # =========================================================================
    # Run Management
    # =========================================================================
    
    async def _execute_scheduled_workflow(self, schedule_id: str, workflow_id: str):
        """Internal method to execute a scheduled workflow."""
        run_id = f"run_{uuid.uuid4().hex[:8]}"
        config = self.schedules.get(schedule_id)
        
        if not config:
            logger.error(f"Schedule {schedule_id} not found")
            return
            
        # Create run record
        run = ScheduledRun(
            run_id=run_id,
            workflow_id=workflow_id,
            schedule_id=schedule_id,
            status="running",
            started_at=datetime.now(),
            completed_at=None,
            result=None,
            error=None
        )
        self.runs[run_id] = run
        
        logger.info(f"🚀 Starting scheduled run {run_id} for workflow {workflow_id}")
        
        try:
            # Get executor
            executor = self.workflow_executors.get(workflow_id)
            if not executor:
                raise ValueError(f"No executor found for workflow {workflow_id}")
            
            # Execute with timeout
            result = await asyncio.wait_for(
                executor(workflow_id),
                timeout=config.timeout_seconds
            )
            
            # Success
            run.status = "completed"
            run.result = result
            run.completed_at = datetime.now()
            
            logger.info(f"✅ Run {run_id} completed successfully")
            
            # Send notifications
            if config.notify_on_complete:
                await self._send_notifications(run, config)
                
        except asyncio.TimeoutError:
            run.status = "failed"
            run.error = f"Timeout after {config.timeout_seconds} seconds"
            run.completed_at = datetime.now()
            logger.error(f"⏱️ Run {run_id} timed out")
            
        except Exception as e:
            run.status = "failed"
            run.error = str(e)
            run.completed_at = datetime.now()
            logger.error(f"❌ Run {run_id} failed: {e}")
            
            # Retry logic
            if run.retry_count < config.max_retries:
                run.retry_count += 1
                logger.info(f"🔄 Retrying ({run.retry_count}/{config.max_retries})...")
                # Schedule immediate retry
                self.scheduler.add_job(
                    self._execute_scheduled_workflow,
                    'date',
                    run_date=datetime.now() + timedelta(minutes=5),
                    kwargs={"schedule_id": schedule_id, "workflow_id": workflow_id}
                )
    
    def get_run(self, run_id: str) -> Optional[ScheduledRun]:
        """Get a specific run."""
        return self.runs.get(run_id)
    
    def list_runs(
        self, 
        workflow_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[ScheduledRun]:
        """List workflow runs with optional filters."""
        runs = list(self.runs.values())
        
        if workflow_id:
            runs = [r for r in runs if r.workflow_id == workflow_id]
        if status:
            runs = [r for r in runs if r.status == status]
            
        # Sort by started_at descending
        runs.sort(key=lambda r: r.started_at or datetime.min, reverse=True)
        
        return runs[:limit]
    
    def get_upcoming_runs(self, limit: int = 10) -> List[UpcomingRun]:
        """Get next scheduled runs across all workflows."""
        upcoming = []
        
        for job in self.scheduler.get_jobs():
            if job.next_run_time:
                config = self.schedules.get(job.id)
                if config:
                    upcoming.append(UpcomingRun(
                        workflow_id=config.workflow_id,
                        workflow_name=job.name,
                        schedule_id=job.id,
                        next_run=job.next_run_time,
                        cron_expression=config.cron_expression
                    ))
        
        # Sort by next_run
        upcoming.sort(key=lambda u: u.next_run)
        
        return upcoming[:limit]
    
    # =========================================================================
    # Notifications
    # =========================================================================
    
    def register_notification_handler(self, channel: str, handler: Callable):
        """Register a handler for a notification channel."""
        self.notification_handlers[channel] = handler
        logger.info(f"📢 Registered notification handler: {channel}")
    
    async def _send_notifications(self, run: ScheduledRun, config: ScheduleConfig):
        """Send notifications for a completed run."""
        for channel in config.notify_channels:
            handler = self.notification_handlers.get(channel)
            if handler:
                try:
                    await handler(run)
                    logger.info(f"📤 Sent {channel} notification for run {run.run_id}")
                except Exception as e:
                    logger.error(f"Failed to send {channel} notification: {e}")


# ============================================================================
# Notification Handlers (Examples)
# ============================================================================

async def email_notification_handler(run: ScheduledRun):
    """Send email notification (placeholder)."""
    # In production, integrate with SendGrid, SES, etc.
    logger.info(f"📧 [EMAIL] Workflow {run.workflow_id} {run.status}")
    logger.info(f"   Started: {run.started_at}")
    logger.info(f"   Completed: {run.completed_at}")
    if run.error:
        logger.info(f"   Error: {run.error}")

async def slack_notification_handler(run: ScheduledRun):
    """Send Slack notification (placeholder)."""
    # In production, use Slack webhook
    status_emoji = "✅" if run.status == "completed" else "❌"
    logger.info(f"💬 [SLACK] {status_emoji} Workflow {run.workflow_id} {run.status}")

async def webhook_notification_handler(run: ScheduledRun):
    """Send webhook notification."""
    import httpx
    # Would POST to configured webhook URL
    logger.info(f"🔗 [WEBHOOK] {run.workflow_id} {run.status}")


# ============================================================================
# Singleton Instance
# ============================================================================

_scheduler_instance: Optional[WorkflowScheduler] = None

def get_scheduler() -> WorkflowScheduler:
    """Get the global scheduler instance."""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = WorkflowScheduler()
        # Register default notification handlers
        _scheduler_instance.register_notification_handler("email", email_notification_handler)
        _scheduler_instance.register_notification_handler("slack", slack_notification_handler)
        _scheduler_instance.register_notification_handler("webhook", webhook_notification_handler)
    return _scheduler_instance


# ============================================================================
# Demo / Testing
# ============================================================================

async def demo():
    """Demo the scheduler functionality."""
    scheduler = get_scheduler()
    scheduler.start()
    
    # Define a sample workflow executor
    async def sample_workflow_executor(workflow_id: str) -> Dict:
        logger.info(f"Executing workflow {workflow_id}...")
        await asyncio.sleep(2)  # Simulate work
        return {"status": "success", "items_processed": 42}
    
    # Create a schedule (runs every minute for demo)
    schedule_id = scheduler.create_schedule(
        workflow_id="wf_data_sync",
        workflow_name="Daily Data Sync",
        cron_expression="* * * * *",  # Every minute (for demo)
        executor=sample_workflow_executor,
        notify_on_complete=True,
        notify_channels=["slack", "email"]
    )
    
    print(f"\nSchedule created: {schedule_id}")
    print(f"Upcoming runs: {scheduler.get_upcoming_runs()}")
    
    # Wait for a run
    print("\nWaiting for scheduled execution...")
    await asyncio.sleep(70)  # Wait for next minute
    
    # Check runs
    runs = scheduler.list_runs()
    print(f"\nCompleted runs: {len(runs)}")
    for run in runs:
        print(f"  {run.run_id}: {run.status}")
    
    scheduler.stop()


if __name__ == "__main__":
    asyncio.run(demo())
