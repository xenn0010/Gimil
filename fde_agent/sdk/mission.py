"""
Mission models for the FDE Agent SDK
"""

from enum import Enum
from typing import Optional, List, Dict, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime


class MissionStatus(str, Enum):
    """Status of a mission execution"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class MissionResult:
    """Result of a mission execution"""
    mission_id: str
    status: MissionStatus
    result: Optional[str] = None
    logs: List[str] = field(default_factory=list)
    error: Optional[str] = None
    duration_seconds: float = 0.0
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def success(self) -> bool:
        return self.status == MissionStatus.COMPLETED

    def __str__(self) -> str:
        if self.success:
            return f"Mission {self.mission_id}: SUCCESS in {self.duration_seconds:.1f}s\n{self.result}"
        return f"Mission {self.mission_id}: {self.status.value}\nError: {self.error}"


@dataclass
class Mission:
    """
    A mission definition for the agent.

    Examples:
        # Simple mission
        mission = Mission("Fix the typo in README.md")

        # Mission with parameters
        mission = Mission(
            objective="Review code in {repo}",
            params={"repo": "/path/to/repo"},
            timeout=300
        )

        # Mission with callback
        mission = Mission(
            objective="Run tests",
            on_complete=lambda r: print(f"Done: {r.result}")
        )
    """
    objective: str
    params: Dict[str, str] = field(default_factory=dict)
    timeout: int = 600  # seconds
    metadata: Dict[str, Any] = field(default_factory=dict)
    on_complete: Optional[Callable[[MissionResult], None]] = None
    on_error: Optional[Callable[[MissionResult], None]] = None
    on_log: Optional[Callable[[str], None]] = None

    def __post_init__(self):
        # Fill in parameters
        for key, value in self.params.items():
            self.objective = self.objective.replace(f"{{{key}}}", value)

    @classmethod
    def fix_github_issue(cls, clone_dir: str = "/tmp/oss_contrib") -> "Mission":
        """Pre-built mission: Find and fix a GitHub issue"""
        return cls(
            objective=f"""
Find a "good first issue" on GitHub, fix it, and create a PR.

STEPS:
1. Search GitHub API for good-first-issue labels
2. Pick a simple issue (typo, docs, or simple bug)
3. Fork the repo using gh_fork(repo_url, "{clone_dir}")
4. Create a new branch with git_branch
5. Make the fix using edit_file or write_file
6. git_add, git_commit the changes
7. git_push to your fork
8. gh_create_pr to open PR against the original repo
""",
            metadata={"template": "fix-github-issue"}
        )

    @classmethod
    def code_review(cls, repo_path: str) -> "Mission":
        """Pre-built mission: Review code in a repository"""
        return cls(
            objective=f"""
Review the code in {repo_path} and provide feedback.

STEPS:
1. list_directory to see the structure
2. read_file on key files
3. Identify issues: bugs, security, performance, style
4. Provide specific, actionable feedback with file:line references
""",
            metadata={"template": "code-review", "repo": repo_path}
        )

    @classmethod
    def add_tests(cls, file_path: str) -> "Mission":
        """Pre-built mission: Add tests for a file"""
        return cls(
            objective=f"""
Add comprehensive unit tests for {file_path}.

STEPS:
1. read_file to understand the code
2. Identify all testable functions/classes
3. write_file to create test file with pytest tests
4. run_tests to verify tests pass
""",
            metadata={"template": "add-tests", "file": file_path}
        )

    @classmethod
    def refactor(cls, file_path: str, goal: str = "improve code quality") -> "Mission":
        """Pre-built mission: Refactor a file"""
        return cls(
            objective=f"""
Refactor {file_path} to {goal}.

STEPS:
1. read_file to understand current code
2. Identify improvements (DRY, SOLID, clarity, performance)
3. edit_file to make targeted changes
4. run_tests to verify nothing broke
""",
            metadata={"template": "refactor", "file": file_path, "goal": goal}
        )

    @classmethod
    def fix_bug(cls, description: str, repo_path: str = ".") -> "Mission":
        """Pre-built mission: Fix a specific bug"""
        return cls(
            objective=f"""
Fix the following bug in {repo_path}:

{description}

STEPS:
1. search_codebase to find relevant files
2. read_file to understand the code
3. Identify the root cause
4. edit_file to fix the bug
5. run_tests to verify the fix
6. git_add, git_commit with descriptive message
""",
            metadata={"template": "fix-bug", "repo": repo_path}
        )
