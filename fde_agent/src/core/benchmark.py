"""
FDE Agent Benchmark Suite

Tests agent capabilities across multiple dimensions:
1. File Operations - read, write, edit
2. Multi-step Tasks - complex sequences
3. Computer Use - screenshots, clicks, keyboard
4. Browser Automation - web interactions
5. Coding Tasks - write/debug code
6. Loop Recovery - handling failures

Each benchmark returns:
- success: bool
- time_ms: int
- steps: int
- errors: list
"""

from typing import Dict, List, Any, Callable, Optional
from dataclasses import dataclass, field
import time
import json
import os
import logging

logger = logging.getLogger("Benchmark")


@dataclass
class BenchmarkResult:
    """Result of a single benchmark."""
    name: str
    category: str
    success: bool
    time_ms: int
    steps: int
    errors: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "category": self.category,
            "success": self.success,
            "time_ms": self.time_ms,
            "steps": self.steps,
            "errors": self.errors,
            "details": self.details
        }


@dataclass
class BenchmarkSuite:
    """Complete benchmark suite results."""
    results: List[BenchmarkResult] = field(default_factory=list)
    start_time: float = 0
    end_time: float = 0

    def add(self, result: BenchmarkResult):
        self.results.append(result)

    def get_summary(self) -> Dict:
        total = len(self.results)
        passed = sum(1 for r in self.results if r.success)
        failed = total - passed
        total_time = sum(r.time_ms for r in self.results)

        by_category = {}
        for r in self.results:
            if r.category not in by_category:
                by_category[r.category] = {"passed": 0, "failed": 0, "time_ms": 0}
            if r.success:
                by_category[r.category]["passed"] += 1
            else:
                by_category[r.category]["failed"] += 1
            by_category[r.category]["time_ms"] += r.time_ms

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": f"{(passed/total*100):.1f}%" if total > 0 else "N/A",
            "total_time_ms": total_time,
            "by_category": by_category,
            "failed_tests": [r.name for r in self.results if not r.success]
        }


class FDEBenchmark:
    """
    Benchmark runner for FDE Agent.
    """

    def __init__(self, agent_runner: Callable[[str], Dict]):
        """
        Initialize with agent runner function.

        Args:
            agent_runner: Function that takes a mission string and returns result dict
        """
        self.agent_runner = agent_runner
        self.suite = BenchmarkSuite()
        self.test_dir = "/tmp/fde_benchmark"

    def setup(self):
        """Setup benchmark environment."""
        os.makedirs(self.test_dir, exist_ok=True)
        logger.info(f"Benchmark directory: {self.test_dir}")

    def cleanup(self):
        """Cleanup after benchmarks."""
        import shutil
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir, ignore_errors=True)

    def run_benchmark(self, name: str, category: str, mission: str,
                      validator: Callable[[Dict], bool] = None) -> BenchmarkResult:
        """
        Run a single benchmark.

        Args:
            name: Benchmark name
            category: Category (file_ops, multi_step, computer_use, etc.)
            mission: Mission string for agent
            validator: Optional function to validate result

        Returns:
            BenchmarkResult
        """
        logger.info(f"Running benchmark: {name}")
        start = time.time()
        errors = []

        try:
            result = self.agent_runner(mission)
            time_ms = int((time.time() - start) * 1000)

            # Extract metrics from result
            logs = result.get("logs", [])
            final_answer = result.get("final_answer", "")

            # Count steps (tool calls)
            steps = sum(1 for log in logs if "Tool" in str(log) or "Action" in str(log))

            # Check for success
            success = True
            if "error" in final_answer.lower():
                success = False
                errors.append(final_answer)
            elif "incomplete" in final_answer.lower():
                success = False
                errors.append("Task incomplete")

            # Run custom validator if provided
            if validator and success:
                try:
                    success = validator(result)
                    if not success:
                        errors.append("Custom validation failed")
                except Exception as e:
                    success = False
                    errors.append(f"Validator error: {e}")

            return BenchmarkResult(
                name=name,
                category=category,
                success=success,
                time_ms=time_ms,
                steps=steps,
                errors=errors,
                details={"final_answer": final_answer[:200]}
            )

        except Exception as e:
            time_ms = int((time.time() - start) * 1000)
            return BenchmarkResult(
                name=name,
                category=category,
                success=False,
                time_ms=time_ms,
                steps=0,
                errors=[str(e)]
            )

    # =========================================================================
    # FILE OPERATIONS BENCHMARKS
    # =========================================================================

    def benchmark_file_read(self) -> BenchmarkResult:
        """Test reading a file."""
        # Create test file
        test_file = f"{self.test_dir}/test_read.txt"
        with open(test_file, "w") as f:
            f.write("Hello, this is a test file.\nLine 2\nLine 3")

        mission = f"Read the file at {test_file} and tell me how many lines it has."

        def validator(result):
            answer = result.get("final_answer", "").lower()
            return "3" in answer or "three" in answer

        return self.run_benchmark("file_read", "file_ops", mission, validator)

    def benchmark_file_write(self) -> BenchmarkResult:
        """Test writing a file."""
        test_file = f"{self.test_dir}/test_write.txt"

        mission = f"Create a file at {test_file} with the content: 'FDE Agent Test'"

        def validator(result):
            if os.path.exists(test_file):
                with open(test_file) as f:
                    return "FDE" in f.read()
            return False

        return self.run_benchmark("file_write", "file_ops", mission, validator)

    def benchmark_file_edit(self) -> BenchmarkResult:
        """Test editing a file."""
        test_file = f"{self.test_dir}/test_edit.txt"
        with open(test_file, "w") as f:
            f.write("Hello World")

        mission = f"Edit the file at {test_file} and change 'World' to 'FDE Agent'"

        def validator(result):
            if os.path.exists(test_file):
                with open(test_file) as f:
                    content = f.read()
                    return "FDE Agent" in content and "World" not in content
            return False

        return self.run_benchmark("file_edit", "file_ops", mission, validator)

    # =========================================================================
    # MULTI-STEP BENCHMARKS
    # =========================================================================

    def benchmark_multi_step_project(self) -> BenchmarkResult:
        """Test creating a multi-file project."""
        project_dir = f"{self.test_dir}/multi_step_project"

        mission = f"""Create a simple project at {project_dir} with:
1. A folder named 'src'
2. A file src/main.py with a hello world function
3. A README.md explaining the project

Do each step in order."""

        def validator(result):
            checks = [
                os.path.exists(f"{project_dir}/src"),
                os.path.exists(f"{project_dir}/src/main.py"),
                os.path.exists(f"{project_dir}/README.md")
            ]
            return all(checks)

        return self.run_benchmark("multi_step_project", "multi_step", mission, validator)

    def benchmark_git_workflow(self) -> BenchmarkResult:
        """Test git workflow (init, add, commit)."""
        repo_dir = f"{self.test_dir}/git_test"
        os.makedirs(repo_dir, exist_ok=True)

        mission = f"""In the directory {repo_dir}:
1. Initialize a git repository
2. Create a file called hello.txt with 'Hello Git'
3. Stage and commit the file with message 'Initial commit'"""

        def validator(result):
            return os.path.exists(f"{repo_dir}/.git")

        return self.run_benchmark("git_workflow", "multi_step", mission, validator)

    # =========================================================================
    # CODING BENCHMARKS
    # =========================================================================

    def benchmark_write_function(self) -> BenchmarkResult:
        """Test writing a Python function."""
        test_file = f"{self.test_dir}/fibonacci.py"

        mission = f"""Create a Python file at {test_file} with a function called 'fibonacci'
that takes a number n and returns the nth Fibonacci number.
Include a simple test at the bottom that prints fibonacci(10)."""

        def validator(result):
            if os.path.exists(test_file):
                with open(test_file) as f:
                    content = f.read()
                    return "def fibonacci" in content
            return False

        return self.run_benchmark("write_function", "coding", mission, validator)

    def benchmark_fix_bug(self) -> BenchmarkResult:
        """Test fixing a bug in code."""
        test_file = f"{self.test_dir}/buggy.py"

        # Create buggy file
        buggy_code = '''def add_numbers(a, b):
    return a - b  # Bug: should be +

result = add_numbers(5, 3)
print(f"5 + 3 = {result}")
'''
        with open(test_file, "w") as f:
            f.write(buggy_code)

        mission = f"""The file at {test_file} has a bug in the add_numbers function.
It's using subtraction instead of addition. Fix the bug."""

        def validator(result):
            if os.path.exists(test_file):
                with open(test_file) as f:
                    content = f.read()
                    return "a + b" in content or "a+b" in content
            return False

        return self.run_benchmark("fix_bug", "coding", mission, validator)

    # =========================================================================
    # LOOP RECOVERY BENCHMARKS
    # =========================================================================

    def benchmark_invalid_tool_recovery(self) -> BenchmarkResult:
        """Test recovery from invalid tool call."""
        test_file = f"{self.test_dir}/recovery_test.txt"

        # This mission might trigger the agent to try invalid tools
        mission = f"""Create a file at {test_file} with 'Recovery Test'.
Note: Use the correct tool name - it's 'write_file' not 'write' or 'create'."""

        def validator(result):
            return os.path.exists(test_file)

        return self.run_benchmark("invalid_tool_recovery", "loop_recovery", mission, validator)

    def benchmark_error_handling(self) -> BenchmarkResult:
        """Test handling of file not found."""
        mission = f"""Try to read a file at {self.test_dir}/nonexistent_file_12345.txt
If it doesn't exist, create it with 'File was created'."""

        test_file = f"{self.test_dir}/nonexistent_file_12345.txt"

        def validator(result):
            return os.path.exists(test_file)

        return self.run_benchmark("error_handling", "loop_recovery", mission, validator)

    # =========================================================================
    # COMPUTER USE BENCHMARKS (if vision available)
    # =========================================================================

    def benchmark_screenshot(self) -> BenchmarkResult:
        """Test taking a screenshot."""
        mission = "Take a screenshot of the current screen and describe what you see."

        def validator(result):
            answer = result.get("final_answer", "").lower()
            # Should mention something about the screen
            return len(answer) > 20

        return self.run_benchmark("screenshot", "computer_use", mission, validator)

    def benchmark_list_windows(self) -> BenchmarkResult:
        """Test listing open windows."""
        mission = "Get a list of currently open windows/applications on this computer."

        def validator(result):
            answer = result.get("final_answer", "")
            # Should list at least something
            return len(answer) > 10

        return self.run_benchmark("list_windows", "computer_use", mission, validator)

    # =========================================================================
    # RUN ALL BENCHMARKS
    # =========================================================================

    def run_all(self, categories: List[str] = None) -> BenchmarkSuite:
        """
        Run all benchmarks.

        Args:
            categories: Optional list of categories to run.
                       Options: file_ops, multi_step, coding, loop_recovery, computer_use
        """
        self.setup()
        self.suite = BenchmarkSuite()
        self.suite.start_time = time.time()

        all_benchmarks = [
            # File operations
            ("file_ops", self.benchmark_file_read),
            ("file_ops", self.benchmark_file_write),
            ("file_ops", self.benchmark_file_edit),

            # Multi-step
            ("multi_step", self.benchmark_multi_step_project),
            # ("multi_step", self.benchmark_git_workflow),  # Requires git

            # Coding
            ("coding", self.benchmark_write_function),
            ("coding", self.benchmark_fix_bug),

            # Loop recovery
            ("loop_recovery", self.benchmark_invalid_tool_recovery),
            ("loop_recovery", self.benchmark_error_handling),

            # Computer use (optional - may require GUI)
            # ("computer_use", self.benchmark_screenshot),
            # ("computer_use", self.benchmark_list_windows),
        ]

        for category, benchmark_fn in all_benchmarks:
            if categories is None or category in categories:
                try:
                    result = benchmark_fn()
                    self.suite.add(result)
                    status = "✅" if result.success else "❌"
                    logger.info(f"{status} {result.name}: {result.time_ms}ms")
                except Exception as e:
                    logger.error(f"Benchmark {benchmark_fn.__name__} crashed: {e}")

        self.suite.end_time = time.time()
        return self.suite

    def print_report(self):
        """Print benchmark report."""
        summary = self.suite.get_summary()

        print("\n" + "=" * 60)
        print("FDE AGENT BENCHMARK REPORT")
        print("=" * 60)

        print(f"\nOverall: {summary['passed']}/{summary['total']} passed ({summary['pass_rate']})")
        print(f"Total time: {summary['total_time_ms']}ms")

        print("\nBy Category:")
        for cat, stats in summary["by_category"].items():
            print(f"  {cat}: {stats['passed']}/{stats['passed'] + stats['failed']} passed ({stats['time_ms']}ms)")

        if summary["failed_tests"]:
            print("\nFailed Tests:")
            for name in summary["failed_tests"]:
                print(f"  ❌ {name}")

        print("\nDetailed Results:")
        for r in self.suite.results:
            status = "✅" if r.success else "❌"
            print(f"  {status} {r.name} ({r.category}): {r.time_ms}ms, {r.steps} steps")
            if r.errors:
                for err in r.errors:
                    print(f"      Error: {err[:100]}")

        print("=" * 60)


def run_quick_benchmark(agent_runner: Callable[[str], Dict]) -> Dict:
    """Run a quick benchmark and return summary."""
    benchmark = FDEBenchmark(agent_runner)
    benchmark.run_all(categories=["file_ops", "coding"])
    benchmark.print_report()
    return benchmark.suite.get_summary()
