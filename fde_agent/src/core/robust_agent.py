"""
Robust FDE Agent

Integrates all improvements:
1. Tool Validator - prevents hallucinated tools
2. Loop Detector - stops repeated failures
3. Engineering Workflow - Plan → Execute → Verify
4. Smart Memory - context management

This is the production-ready agent.
"""

from typing import List, Dict, Any, Optional
import json
import logging
import re

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from src.core.config import settings
from src.core.llm import ChatCWM
from src.core.tool_validator import ToolValidator, LoopDetector, ValidatedToolExecutor

# Import all tools
from src.tools.dev_tools import (
    read_file, write_file, list_directory, edit_file,
    git_status, git_diff, git_add, git_commit, git_push, git_pull,
    git_branch, git_log, git_clone,
    gh_create_pr, gh_list_prs, gh_view_pr, gh_list_issues, gh_fork,
    run_python, run_node, run_tests,
    open_in_vscode, search_codebase,
    docker_build, docker_run, docker_ps, docker_logs, docker_stop,
    http_get, http_post, curl_command
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("RobustFDE")


# System prompt that emphasizes using EXACT tool names
ROBUST_SYSTEM_PROMPT = """You are an expert software engineer agent. Be CONCISE. Execute tools, don't explain.

CRITICAL RULES:
1. Use EXACT tool names from the list below. Do not invent tools.
2. If a tool fails, try a DIFFERENT approach - don't repeat the same action.
3. Check tool results before proceeding.
4. When done, say: Final Answer: [summary]

FORMAT (exactly):
Action: tool_name
Action Input: {{"param": "value"}}

AVAILABLE TOOLS:
{tools}

IMPORTANT: Only use tools from the list above. If you need functionality not listed,
use an available tool creatively or state you cannot complete the task.
"""


class RobustFDEAgent:
    """
    FDE Agent with validation, loop detection, and engineering discipline.
    """

    def __init__(self, cwm_url: str = None):
        # Initialize LLM
        self.model = ChatCWM(
            base_url=cwm_url or settings.CWM_URL,
            model_name="facebook/cwm",
            temperature=0,
            max_tokens=4096,
            timeout=600.0
        )

        # Collect all tools
        self.tools = [
            read_file, write_file, list_directory, edit_file,
            git_status, git_diff, git_add, git_commit, git_push,
            git_pull, git_branch, git_log, git_clone,
            gh_create_pr, gh_list_prs, gh_view_pr, gh_list_issues, gh_fork,
            run_python, run_node, run_tests,
            open_in_vscode, search_codebase,
            docker_build, docker_run, docker_ps, docker_logs, docker_stop,
            http_get, http_post, curl_command,
        ]

        # Initialize validator and loop detector
        self.executor = ValidatedToolExecutor(self.tools)
        self.validator = self.executor.validator
        self.loop_detector = self.executor.loop_detector

        # Build tool map
        self.tool_map = {
            getattr(t, 'name', getattr(t, '__name__', str(t))): t
            for t in self.tools
        }

        logger.info(f"Initialized with {len(self.tools)} tools")

    def _format_tools_for_prompt(self) -> str:
        """Format tools for system prompt."""
        lines = []
        for tool in self.tools:
            name = getattr(tool, 'name', getattr(tool, '__name__', str(tool)))
            desc = getattr(tool, 'description', '')[:80]
            lines.append(f"- {name}: {desc}")
        return "\n".join(lines)

    def _parse_response(self, content: str) -> Optional[Dict[str, Any]]:
        """Parse LLM response for tool calls or final answer."""

        # Check for Final Answer
        if "Final Answer:" in content:
            answer = content.split("Final Answer:")[-1].strip()
            return {"type": "final", "content": answer}

        # Parse Action/Action Input format
        action_match = re.search(r'Action:\s*(\w+)', content)

        if action_match:
            tool_name = action_match.group(1)
            args = {}

            # Try multiple patterns to extract JSON args
            # Pattern 1: Multi-line JSON with balanced braces
            input_start = content.find("Action Input:")
            if input_start != -1:
                json_start = content.find("{", input_start)
                if json_start != -1:
                    # Find matching closing brace
                    brace_count = 0
                    json_end = json_start
                    for i, c in enumerate(content[json_start:]):
                        if c == '{':
                            brace_count += 1
                        elif c == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                json_end = json_start + i + 1
                                break

                    json_str = content[json_start:json_end]
                    try:
                        args = json.loads(json_str)
                    except json.JSONDecodeError:
                        # Try to fix common issues
                        # Fix unescaped newlines in strings
                        try:
                            fixed = json_str.replace('\n', '\\n')
                            args = json.loads(fixed)
                        except:
                            pass

            return {"type": "tool", "name": tool_name, "args": args}

        return None

    def _execute_tool(self, tool_name: str, args: Dict[str, Any]) -> tuple:
        """Execute tool with validation and loop detection."""
        return self.executor.execute(tool_name, args)

    def run(self, mission: str, max_steps: int = 30, print_output: bool = True) -> Dict[str, Any]:
        """
        Run a mission with full validation and loop detection.

        Args:
            mission: The task to accomplish
            max_steps: Maximum number of steps before stopping
            print_output: Whether to print progress

        Returns:
            Dict with logs, final_answer, and stats
        """
        logger.info(f"Starting mission: {mission[:100]}...")

        # Build system message with tool list
        system_content = ROBUST_SYSTEM_PROMPT.format(tools=self._format_tools_for_prompt())
        messages = [
            SystemMessage(content=system_content),
            HumanMessage(content=mission)
        ]

        logs = []
        final_answer = ""
        consecutive_failures = 0
        max_consecutive_failures = 5

        for step in range(max_steps):
            if print_output:
                print(f"\n📍 Step {step + 1}/{max_steps}")

            # Call LLM
            try:
                response = self.model.invoke(messages)
                content = response.content
            except Exception as e:
                logger.error(f"LLM error: {e}")
                logs.append(f"LLM Error: {e}")
                consecutive_failures += 1
                if consecutive_failures >= max_consecutive_failures:
                    final_answer = f"Failed after {consecutive_failures} consecutive errors"
                    break
                continue

            if print_output:
                print(f"💭 {content[:300]}...")

            # Add to conversation
            messages.append(AIMessage(content=content))

            # Parse response
            parsed = self._parse_response(content)

            # Also check for tool_calls attribute
            if not parsed and hasattr(response, 'tool_calls') and response.tool_calls:
                tc = response.tool_calls[0]
                parsed = {
                    "type": "tool",
                    "name": tc.get("name", ""),
                    "args": tc.get("args", {})
                }

            if not parsed:
                # No action found, prompt for action
                logs.append("No action parsed from response")
                messages.append(HumanMessage(content="Please respond with Action: and Action Input: format, or Final Answer: if done."))
                consecutive_failures += 1
                if consecutive_failures >= max_consecutive_failures:
                    final_answer = "Could not parse agent responses"
                    break
                continue

            if parsed["type"] == "final":
                final_answer = parsed["content"]
                logs.append(f"Final Answer: {final_answer[:200]}")
                if print_output:
                    print(f"\n✅ {final_answer}")
                break

            # Execute tool with validation
            tool_name = parsed["name"]
            args = parsed["args"]

            log_entry = f"Tool: {tool_name}({json.dumps(args)[:100]})"
            logs.append(log_entry)
            if print_output:
                print(f"🔧 {log_entry}")

            result, success = self._execute_tool(tool_name, args)

            result_preview = result[:400] if result else "empty"
            logs.append(f"Result: {result_preview}")
            if print_output:
                status = "✅" if success else "❌"
                print(f"{status} {result_preview[:200]}")

            # Add tool result to conversation
            messages.append(HumanMessage(content=f"Tool Result:\n{result_preview}"))

            if success:
                consecutive_failures = 0
            else:
                consecutive_failures += 1
                if consecutive_failures >= max_consecutive_failures:
                    final_answer = f"Too many consecutive failures. Last error: {result[:200]}"
                    break

        else:
            # Max steps reached
            final_answer = "Mission incomplete - reached maximum steps"

        # Get stats
        stats = self.executor.get_stats()

        if print_output:
            print(f"\n📊 Stats: {stats}")

        return {
            "logs": logs,
            "final_answer": final_answer,
            "stats": stats
        }


# CLI
if __name__ == "__main__":
    import sys

    agent = RobustFDEAgent()

    if len(sys.argv) > 1:
        mission = " ".join(sys.argv[1:])
    else:
        mission = "List files in the current directory and summarize what you find"

    result = agent.run(mission, print_output=True)
    print(f"\n\n=== FINAL ===\n{result['final_answer']}")
