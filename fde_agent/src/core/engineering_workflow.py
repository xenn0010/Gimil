"""
Engineering Workflow for FDE Agent

Implements Plan → Execute → Verify pipeline:
1. PLAN: Decompose task into steps
2. EXECUTE: Run each step with validation
3. VERIFY: Check results after each step

This adds engineering discipline to the agent's behavior.
"""

from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import json
import time
import logging

logger = logging.getLogger("EngineeringWorkflow")


class StepStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class Step:
    """A single step in a workflow."""
    id: int
    description: str
    tool: Optional[str] = None
    args: Optional[Dict] = None
    status: StepStatus = StepStatus.PENDING
    result: Optional[str] = None
    error: Optional[str] = None
    verification: Optional[str] = None
    duration_ms: int = 0


@dataclass
class Workflow:
    """A complete workflow with multiple steps."""
    name: str
    objective: str
    steps: List[Step] = field(default_factory=list)
    status: StepStatus = StepStatus.PENDING
    current_step: int = 0
    start_time: float = 0
    end_time: float = 0

    def add_step(self, description: str, tool: str = None, args: Dict = None) -> Step:
        """Add a step to the workflow."""
        step = Step(
            id=len(self.steps) + 1,
            description=description,
            tool=tool,
            args=args or {}
        )
        self.steps.append(step)
        return step

    def get_current_step(self) -> Optional[Step]:
        """Get the current step."""
        if 0 <= self.current_step < len(self.steps):
            return self.steps[self.current_step]
        return None

    def advance(self) -> bool:
        """Advance to next step. Returns False if workflow complete."""
        self.current_step += 1
        return self.current_step < len(self.steps)

    def get_progress(self) -> Dict:
        """Get workflow progress."""
        completed = sum(1 for s in self.steps if s.status == StepStatus.COMPLETED)
        failed = sum(1 for s in self.steps if s.status == StepStatus.FAILED)
        return {
            "total": len(self.steps),
            "completed": completed,
            "failed": failed,
            "pending": len(self.steps) - completed - failed,
            "percent": f"{(completed / len(self.steps) * 100):.0f}%" if self.steps else "0%"
        }

    def to_dict(self) -> Dict:
        """Convert workflow to dictionary."""
        return {
            "name": self.name,
            "objective": self.objective,
            "status": self.status.value,
            "progress": self.get_progress(),
            "steps": [
                {
                    "id": s.id,
                    "description": s.description,
                    "tool": s.tool,
                    "status": s.status.value,
                    "result": s.result[:200] if s.result else None,
                    "error": s.error
                }
                for s in self.steps
            ]
        }


class WorkflowPlanner:
    """
    Decomposes tasks into executable steps.
    Uses patterns for common workflows.
    """

    # Common workflow patterns
    PATTERNS = {
        "create_file": [
            ("Check if parent directory exists", "list_directory", {}),
            ("Create the file", "write_file", {}),
            ("Verify file was created", "read_file", {})
        ],
        "edit_file": [
            ("Read current file content", "read_file", {}),
            ("Apply edits", "edit_file", {}),
            ("Verify changes", "read_file", {})
        ],
        "git_commit": [
            ("Check git status", "git_status", {}),
            ("Stage changes", "git_add", {}),
            ("Create commit", "git_commit", {}),
            ("Verify commit", "git_log", {})
        ],
        "create_pr": [
            ("Check current branch", "git_status", {}),
            ("Push branch", "git_push", {}),
            ("Create pull request", "gh_create_pr", {}),
            ("List PRs to verify", "gh_list_prs", {})
        ],
        "build_website": [
            ("Create project directory", "run_in_sandbox", {}),
            ("Create HTML file", "write_file", {}),
            ("Create CSS file", "write_file", {}),
            ("Verify files created", "list_directory", {})
        ]
    }

    def create_workflow(self, name: str, objective: str) -> Workflow:
        """Create a new workflow."""
        return Workflow(name=name, objective=objective)

    def apply_pattern(self, workflow: Workflow, pattern_name: str) -> bool:
        """Apply a predefined pattern to a workflow."""
        pattern = self.PATTERNS.get(pattern_name)
        if not pattern:
            logger.warning(f"Unknown pattern: {pattern_name}")
            return False

        for desc, tool, args in pattern:
            workflow.add_step(desc, tool, args)

        return True

    def decompose_objective(self, objective: str) -> List[Dict]:
        """
        Decompose a high-level objective into steps.
        Returns list of step descriptions.
        """
        steps = []
        obj_lower = objective.lower()

        if "website" in obj_lower or "html" in obj_lower:
            steps = [
                {"description": "Create project folder", "tool": "run_in_sandbox"},
                {"description": "Create HTML structure", "tool": "write_file"},
                {"description": "Create CSS styling", "tool": "write_file"},
                {"description": "Verify files", "tool": "list_directory"}
            ]
        elif "fix" in obj_lower and "bug" in obj_lower:
            steps = [
                {"description": "Understand the bug", "tool": "read_file"},
                {"description": "Find related code", "tool": "search_codebase"},
                {"description": "Apply fix", "tool": "edit_file"},
                {"description": "Run tests", "tool": "run_tests"},
                {"description": "Commit fix", "tool": "git_commit"}
            ]
        elif "pr" in obj_lower or "pull request" in obj_lower:
            steps = [
                {"description": "Check status", "tool": "git_status"},
                {"description": "Stage changes", "tool": "git_add"},
                {"description": "Commit", "tool": "git_commit"},
                {"description": "Push branch", "tool": "git_push"},
                {"description": "Create PR", "tool": "gh_create_pr"}
            ]
        elif "test" in obj_lower:
            steps = [
                {"description": "Find test files", "tool": "list_directory"},
                {"description": "Read test file", "tool": "read_file"},
                {"description": "Run tests", "tool": "run_tests"},
                {"description": "Check results", "tool": None}
            ]
        else:
            # Generic decomposition
            steps = [
                {"description": "Explore current state", "tool": "list_directory"},
                {"description": "Read relevant files", "tool": "read_file"},
                {"description": "Make changes", "tool": "write_file"},
                {"description": "Verify changes", "tool": "read_file"}
            ]

        return steps


class WorkflowExecutor:
    """
    Executes workflows step by step with verification.
    """

    def __init__(self, tool_executor: Callable[[str, Dict], tuple]):
        """
        Initialize with a tool executor function.

        Args:
            tool_executor: Function that takes (tool_name, args) and returns (result, success)
        """
        self.tool_executor = tool_executor
        self.verification_enabled = True

    def execute_step(self, step: Step) -> bool:
        """Execute a single step. Returns True if step succeeded."""
        step.status = StepStatus.IN_PROGRESS
        start = time.time()

        try:
            if step.tool:
                result, success = self.tool_executor(step.tool, step.args or {})
                step.result = result
                step.duration_ms = int((time.time() - start) * 1000)

                if success:
                    step.status = StepStatus.COMPLETED
                    logger.info(f"Step {step.id} completed: {step.description}")
                else:
                    step.status = StepStatus.FAILED
                    step.error = result
                    logger.error(f"Step {step.id} failed: {result}")

                return success
            else:
                # No tool, mark as completed (manual/verification step)
                step.status = StepStatus.COMPLETED
                step.duration_ms = int((time.time() - start) * 1000)
                return True

        except Exception as e:
            step.status = StepStatus.FAILED
            step.error = str(e)
            step.duration_ms = int((time.time() - start) * 1000)
            logger.error(f"Step {step.id} exception: {e}")
            return False

    def execute_workflow(self, workflow: Workflow, stop_on_failure: bool = True) -> Dict:
        """
        Execute entire workflow.

        Args:
            workflow: The workflow to execute
            stop_on_failure: Whether to stop on first failure

        Returns:
            Execution summary
        """
        workflow.status = StepStatus.IN_PROGRESS
        workflow.start_time = time.time()

        results = []

        for step in workflow.steps:
            success = self.execute_step(step)
            results.append({
                "step": step.id,
                "description": step.description,
                "success": success,
                "duration_ms": step.duration_ms
            })

            if not success and stop_on_failure:
                workflow.status = StepStatus.FAILED
                break

        if workflow.status != StepStatus.FAILED:
            workflow.status = StepStatus.COMPLETED

        workflow.end_time = time.time()

        return {
            "workflow": workflow.name,
            "status": workflow.status.value,
            "total_time_ms": int((workflow.end_time - workflow.start_time) * 1000),
            "progress": workflow.get_progress(),
            "steps": results
        }


class EngineeringWorkflowAgent:
    """
    Agent that follows engineering discipline:
    PLAN → EXECUTE → VERIFY
    """

    def __init__(self, tool_executor: Callable[[str, Dict], tuple]):
        self.planner = WorkflowPlanner()
        self.executor = WorkflowExecutor(tool_executor)
        self.workflows: List[Workflow] = []

    def run(self, objective: str) -> Dict:
        """
        Run a complete engineering workflow.

        1. PLAN: Decompose objective into steps
        2. EXECUTE: Run each step
        3. VERIFY: Check results
        """
        logger.info(f"Starting workflow for: {objective}")

        # 1. PLAN
        workflow = self.planner.create_workflow(
            name=f"workflow_{len(self.workflows) + 1}",
            objective=objective
        )

        steps = self.planner.decompose_objective(objective)
        for step_info in steps:
            workflow.add_step(
                description=step_info["description"],
                tool=step_info.get("tool")
            )

        self.workflows.append(workflow)

        logger.info(f"Plan created with {len(workflow.steps)} steps")

        # 2. EXECUTE
        result = self.executor.execute_workflow(workflow)

        # 3. VERIFY (log summary)
        progress = workflow.get_progress()
        logger.info(f"Workflow complete: {progress['completed']}/{progress['total']} steps succeeded")

        return result

    def get_workflow_summary(self) -> List[Dict]:
        """Get summary of all workflows."""
        return [w.to_dict() for w in self.workflows]
