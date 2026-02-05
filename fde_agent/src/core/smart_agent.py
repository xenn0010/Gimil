"""
Smart FDE Agent with Full Context Utilization

This agent properly uses the 131K context window by:
1. Actively retrieving relevant context before each LLM call
2. Caching files to avoid re-reading
3. Detecting loops and repeated failures
4. Learning from past sessions
"""

from typing import List, Dict, Any, Optional
import json
import logging

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from langchain_core.tools import BaseTool

from src.core.config import settings
from src.core.llm import ChatCWM
from src.core.smart_memory import SmartMemory

# Tools
from src.tools.dev_tools import (
    read_file as _read_file, write_file, list_directory, edit_file,
    git_status, git_diff, git_add, git_commit, git_push, git_pull,
    git_branch, git_log, git_clone,
    gh_create_pr, gh_list_prs, gh_view_pr, gh_list_issues, gh_fork,
    run_python, run_node, run_tests,
    open_in_vscode, search_codebase,
    docker_build, docker_run, docker_ps, docker_logs, docker_stop,
    http_get, http_post, curl_command
)
from src.tools.browser_tools import (
    browser_open_url, browser_get_page_content, browser_click_element,
    browser_fill_field, browser_select_option, browser_scroll,
    browser_submit_form, browser_wait_for_page_load
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SmartFDE")


# =============================================================================
# SMART SYSTEM PROMPT
# =============================================================================

SMART_SYSTEM_PROMPT = """You are an expert software engineer agent with access to memory and tools.

## CONTEXT AWARENESS
The context below contains:
- MISSION: Your current objective
- RELEVANT PAST EXPERIENCE: What worked/failed in similar missions
- RELEVANT CODE: Code snippets that might help
- FILES IN MEMORY: Files you've already read (don't re-read these!)
- RECENT ACTIONS: What you've done so far
- KEY FINDINGS: Important discoveries
- ERRORS TO AVOID: Past failures (don't repeat these!)

## RULES
1. CHECK MEMORY FIRST: Before reading a file, check if it's already in FILES IN MEMORY
2. DON'T REPEAT FAILURES: Check ERRORS TO AVOID before trying something
3. USE FINDINGS: The KEY FINDINGS contain important info - use it
4. LEARN FROM PAST: RELEVANT PAST EXPERIENCE shows what worked before

## FORMAT
Action: tool_name
Action Input: {{"key": "value"}}

When done:
Final Answer: [summary of what you accomplished]

## TOOLS
{tools}
"""


# =============================================================================
# MEMORY-AWARE TOOL WRAPPERS
# =============================================================================

class MemoryAwareReadFile:
    """Wrapper for read_file that checks cache first"""

    def __init__(self, memory: SmartMemory):
        self.memory = memory
        self.name = "read_file"
        self.description = """Read a file's contents. Checks memory cache first to avoid re-reading.

Args:
    file_path: Path to the file to read
"""

    def __call__(self, file_path: str) -> str:
        # Check cache first
        cached = self.memory.get_cached_file(file_path)
        if cached:
            logger.info(f"[Memory] Cache hit for {file_path}")
            return f"[FROM CACHE] {cached}"

        # Read from disk
        result = _read_file.invoke({"file_path": file_path})

        # Cache if successful
        if not result.startswith("Error"):
            self.memory.cache_file(file_path, result)

        return result


# =============================================================================
# SMART AGENT
# =============================================================================

class SmartFDEAgent:
    """
    FDE Agent with intelligent context management.

    Uses full 131K context window by:
    - Building fresh context before each LLM call
    - Caching files to avoid re-reading
    - Detecting and preventing loops
    - Learning from past sessions
    """

    def __init__(self, cwm_url: str = settings.CWM_URL):
        # Initialize smart memory
        self.memory = SmartMemory(db_path=".fde_smart_memory")

        # Initialize LLM
        self.model = ChatCWM(
            base_url=cwm_url,
            model_name="facebook/cwm",
            temperature=0,
            max_tokens=4096,
            timeout=600.0
        )

        # Initialize tools (sets self.tool_map internally)
        self.tools = self._init_tools()

    def _init_tools(self) -> List:
        """Initialize tools with memory-aware wrappers"""
        tools = [
            _read_file,
            write_file, list_directory, edit_file,
            git_status, git_diff, git_add, git_commit, git_push,
            git_pull, git_branch, git_log, git_clone,
            gh_create_pr, gh_list_prs, gh_view_pr, gh_list_issues, gh_fork,
            run_python, run_node, run_tests,
            open_in_vscode, search_codebase,
            docker_build, docker_run, docker_ps, docker_logs, docker_stop,
            http_get, http_post, curl_command,
            browser_open_url, browser_get_page_content, browser_click_element,
            browser_fill_field, browser_select_option, browser_scroll,
            browser_submit_form, browser_wait_for_page_load
        ]

        # Build tool map with proper names
        self.tool_map = {}
        for tool in tools:
            if hasattr(tool, 'name'):
                self.tool_map[tool.name] = tool
            elif hasattr(tool, '__name__'):
                self.tool_map[tool.__name__] = tool

        return tools

    def _format_tools_for_prompt(self) -> str:
        """Format tools for the system prompt"""
        lines = []
        for tool in self.tools:
            name = tool.name if hasattr(tool, 'name') else str(tool)
            desc = tool.description[:50] if hasattr(tool, 'description') else ""
            lines.append(f"- {name}: {desc}")
        return "\n".join(lines)

    def _build_messages(self, current_step: str = "") -> List:
        """Build messages with full context"""
        # Get smart context from memory
        context = self.memory.build_context_for_llm(current_step)

        # Build system message with tools
        system_content = SMART_SYSTEM_PROMPT.format(tools=self._format_tools_for_prompt())
        system_content += f"\n\n{context}"

        return [SystemMessage(content=system_content)]

    def _execute_tool(self, tool_name: str, args: Dict[str, Any]) -> str:
        """Execute a tool with memory integration"""

        # Special handling for read_file - check cache
        if tool_name == "read_file" and "file_path" in args:
            file_path = args["file_path"]

            # Check if already in memory
            cached = self.memory.get_cached_file(file_path)
            if cached:
                logger.info(f"[Memory] Cache hit: {file_path}")
                self.memory.record_action(tool_name, args, "[FROM CACHE]", success=True)
                return f"[ALREADY IN MEMORY - see FILES IN MEMORY section]\n{cached[:500]}..."

        # Check for repeated action (loop detection)
        if self.memory.is_repeated_action(tool_name, args):
            similar_errors = self.memory.get_similar_past_errors(tool_name)
            if similar_errors:
                logger.warning(f"[Memory] Detected repeated action that failed before!")
                return f"WARNING: You already tried this exact action. Previous error: {similar_errors[-1].result[:200]}"

        # Execute the tool
        tool = self.tool_map.get(tool_name)
        if not tool:
            return f"Error: Unknown tool '{tool_name}'"

        try:
            if hasattr(tool, 'invoke'):
                result = tool.invoke(args)
            else:
                result = tool(**args)

            # Record success
            self.memory.record_action(tool_name, args, str(result), success=True)

            # Cache file if it was a read
            if tool_name == "read_file" and "file_path" in args and not str(result).startswith("Error"):
                self.memory.cache_file(args["file_path"], str(result))

            return str(result)

        except Exception as e:
            error_msg = f"Error: {str(e)}"
            self.memory.record_action(tool_name, args, error_msg, success=False)
            return error_msg

    def _parse_response(self, response) -> Optional[Dict[str, Any]]:
        """Parse LLM response for tool calls"""
        import re

        # First check if response has tool_calls attribute (from LLM)
        if hasattr(response, 'tool_calls') and response.tool_calls:
            tc = response.tool_calls[0]
            args = tc.get("args", tc.get("arguments", {}))

            # Ensure args is a dict
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    # If it's a simple string, wrap it
                    args = {"input": args}
            elif not isinstance(args, dict):
                args = {}

            return {
                "type": "tool",
                "name": tc.get("name", tc.get("function", "")),
                "args": args
            }

        # Otherwise parse from content
        content = response.content if hasattr(response, 'content') else str(response)

        # Check for Final Answer
        if "Final Answer:" in content:
            return {"type": "final", "content": content.split("Final Answer:")[-1].strip()}

        # Parse Action/Action Input
        action_match = re.search(r'Action:\s*(\w+)', content)
        input_match = re.search(r'Action Input:\s*({.+?})', content, re.DOTALL)

        if action_match:
            tool_name = action_match.group(1)
            args = {}

            if input_match:
                try:
                    args = json.loads(input_match.group(1))
                except json.JSONDecodeError:
                    pass

            return {"type": "tool", "name": tool_name, "args": args}

        return None

    def run(self, mission: str, max_steps: int = 50, print_output: bool = True) -> Dict[str, Any]:
        """
        Run a mission with smart memory management.

        Each step:
        1. Build fresh context from memory
        2. Call LLM
        3. Execute tool (with caching/loop detection)
        4. Update memory
        5. Repeat until done
        """
        logger.info(f"Starting Smart Mission: {mission}")

        # Initialize memory for this mission
        self.memory.start_mission(mission)

        logs = []
        final_answer = ""
        conversation_history = []  # Track conversation for context

        try:
            for step in range(max_steps):
                # 1. Build messages with current memory state
                messages = self._build_messages(current_step=f"Step {step+1}")

                # First step: include the mission
                if step == 0:
                    messages.append(HumanMessage(content=mission))
                else:
                    # Add conversation history
                    messages.extend(conversation_history[-6:])  # Last 3 exchanges

                # 2. Call LLM
                if print_output:
                    stats = self.memory.get_stats()
                    print(f"\n📊 Step {step+1} | Files: {stats['cached_files']} | Actions: {stats['actions']} | Errors: {stats['errors']}")

                response = None
                try:
                    response = self.model.invoke(messages)
                    content = response.content
                except Exception as e:
                    logger.error(f"LLM call failed: {e}")
                    content = f"Error calling LLM: {e}"
                    # Create a fake response for error case
                    response = AIMessage(content=content)

                if print_output:
                    print(f"💭 Agent: {content[:400]}...")

                # Add to conversation history
                conversation_history.append(AIMessage(content=content))

                # 3. Parse response (pass full response object for tool_calls)
                parsed = self._parse_response(response)

                if not parsed:
                    # No clear action, prompt for action
                    self.memory.add_finding("Agent produced unclear output", source="parsing")
                    conversation_history.append(HumanMessage(content="Please respond with Action: and Action Input: format."))
                    continue

                if parsed["type"] == "final":
                    final_answer = parsed["content"]
                    logs.append(f"✅ Final Answer: {final_answer[:200]}...")
                    if print_output:
                        print(f"\n✅ DONE: {final_answer}")
                    break

                # 4. Execute tool
                tool_name = parsed["name"]
                args = parsed["args"]

                log_entry = f"🔧 {tool_name}({json.dumps(args)[:100]})"
                logs.append(log_entry)
                if print_output:
                    print(f"\n{log_entry}")

                result = self._execute_tool(tool_name, args)

                result_preview = result[:300] if result else "empty"
                logs.append(f"📋 Result: {result_preview}...")
                if print_output:
                    print(f"📋 Result: {result_preview}...")

                # Add tool result to conversation
                conversation_history.append(HumanMessage(content=f"Tool Result:\n{result_preview}"))

            else:
                # Max steps reached
                final_answer = "Mission incomplete - reached maximum steps"
                self.memory.add_finding("Hit max steps limit", source="agent", importance=0.8)

        except Exception as e:
            final_answer = f"Error during execution: {str(e)}"
            logger.error(f"Mission failed: {e}")

        finally:
            # End mission and save learnings
            success = "error" not in final_answer.lower() and "incomplete" not in final_answer.lower()
            self.memory.end_mission(success=success, summary=final_answer)

            if print_output:
                stats = self.memory.get_stats()
                print(f"\n📊 Final Stats: {stats}")

        return {
            "logs": logs,
            "final_answer": final_answer,
            "stats": self.memory.get_stats()
        }

    def index_project(self, directory: str) -> int:
        """Index a project for semantic search"""
        return self.memory.index_directory(directory)


# =============================================================================
# CLI
# =============================================================================

if __name__ == "__main__":
    import sys

    agent = SmartFDEAgent()

    if len(sys.argv) > 1:
        mission = " ".join(sys.argv[1:])
    else:
        mission = "List files in the current directory and describe what you find"

    result = agent.run(mission, print_output=True)
    print(f"\n\nFinal: {result['final_answer']}")
