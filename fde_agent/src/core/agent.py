from typing import TypedDict, List, Dict, Any, Annotated, Callable
import operator
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage
from pydantic import BaseModel, Field
import json
import logging

# Core imports
from src.core.config import settings
from src.core.dependencies import deps
from src.core.llm import ChatCWM
from src.core.memory import HierarchicalMemory
from src.sandbox.manager import SandboxManager
from src.tools.sandbox_tool import run_in_sandbox
from src.tools.factory import spawn_new_tool
from src.tools.vision_tools import parse_screenshot, find_element_to_click, describe_screen
from src.tools.computer_use import (
    take_screenshot, click_at, double_click_at,
    type_text, press_key, open_application, open_file,
    get_active_window, wait_seconds
)
from src.tools.browser_tools import (
    browser_open_url, browser_get_page_content, browser_click_element,
    browser_fill_field, browser_select_option, browser_scroll,
    browser_submit_form, browser_wait_for_page_load
)
from src.tools.dev_tools import (
    # File tools (with truncation to prevent context overflow)
    read_file, write_file, list_directory, edit_file,
    # Git tools
    git_status, git_diff, git_add, git_commit, git_push, git_pull,
    git_branch, git_log, git_clone,
    # GitHub tools
    gh_create_pr, gh_list_prs, gh_view_pr, gh_list_issues, gh_fork,
    # Code execution
    run_python, run_node, run_tests,
    # IDE tools
    open_in_vscode, search_codebase,
    # Docker tools
    docker_build, docker_run, docker_ps, docker_logs, docker_stop,
    # HTTP/API tools
    http_get, http_post, curl_command
)

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FDE_Agent")

# Max output size to prevent context overflow (CWM has 32k context limit)
MAX_TOOL_OUTPUT = 8000

class FDEAgent:
    def __init__(self, cwm_url: str = settings.CWM_URL, minimal_tools: bool = False, memory_enabled: bool = True):
        # Initialize Tools
        self.minimal_tools = minimal_tools
        self.tools = self._init_tools()

        # Initialize Hierarchical Memory System
        self.memory_enabled = memory_enabled
        if memory_enabled:
            self.memory = HierarchicalMemory(
                working_budget=8000,   # ~8K tokens for hot context
                session_budget=4000,   # ~4K tokens for warm context
                db_path=".fde_memory"
            )
        else:
            self.memory = None

        # The main brain - CWM on MI300X
        self.model = ChatCWM(
            base_url=cwm_url,
            model_name="facebook/cwm",
            temperature=0,
            max_tokens=4096,  # Conservative - llm.py will dynamically adjust based on input size
            timeout=600.0  # Long timeout for complex multi-step tasks
        )

        # Create the standard ReAct agent
        # This automatically handles: LLM -> Tool Call -> Tool Execution -> LLM
        self.app = create_react_agent(self.model, self.tools)

    def _init_tools(self):
        """Initialize the 'Survival Kit' tools."""
        tools = []

        # 1. Tool Factory (Self-Improvement) - Always included
        tools.append(spawn_new_tool)

        if self.minimal_tools:
            # Minimal mode: Only essential tools for faster responses
            tools.extend([read_file, write_file, list_directory])
            return tools

        # Full mode: All tools
        # 2. OS / Shell (Safe Sandbox Version)
        tools.append(run_in_sandbox)

        # 3. File System (our own tools with truncation to prevent context overflow)
        tools.extend([read_file, write_file, list_directory, edit_file])

        # 4. Vision Tools (UI Understanding)
        tools.append(parse_screenshot)
        tools.append(find_element_to_click)
        tools.append(describe_screen)

        # 5. Computer Use Tools (Mouse, Keyboard, Screen)
        tools.append(take_screenshot)
        tools.append(click_at)
        tools.append(double_click_at)
        tools.append(type_text)
        tools.append(press_key)
        tools.append(open_application)
        tools.append(open_file)
        tools.append(get_active_window)
        tools.append(wait_seconds)

        # 6. Browser Automation Tools (Safari/Chrome control)
        tools.extend([
            browser_open_url, browser_get_page_content, browser_click_element,
            browser_fill_field, browser_select_option, browser_scroll,
            browser_submit_form, browser_wait_for_page_load
        ])

        # 7. Developer Workflow Tools
        # Git tools
        tools.extend([git_status, git_diff, git_add, git_commit, git_push,
                     git_pull, git_branch, git_log, git_clone])
        # GitHub tools
        tools.extend([gh_create_pr, gh_list_prs, gh_view_pr, gh_list_issues, gh_fork])
        # Code execution
        tools.extend([run_python, run_node, run_tests])
        # IDE tools
        tools.extend([open_in_vscode, search_codebase])
        # Docker tools
        tools.extend([docker_build, docker_run, docker_ps, docker_logs, docker_stop])
        # HTTP/API tools
        tools.extend([http_get, http_post, curl_command])

        return tools

    def run(self, mission_objective: str):
        """
        Kicks off the agent execution (non-streaming).
        Uses hierarchical memory to manage context.
        """
        logger.info(f"Starting Mission: {mission_objective}")

        # Initialize memory for this mission
        if self.memory:
            self.memory.start_mission(mission_objective)
            memory_context = self.memory.get_context_for_llm()
            if memory_context:
                enhanced_mission = f"{memory_context}\n\n---\nCURRENT MISSION:\n{mission_objective}"
            else:
                enhanced_mission = mission_objective
        else:
            enhanced_mission = mission_objective

        # Initial input for the ReAct agent
        inputs = {"messages": [HumanMessage(content=enhanced_mission)]}

        try:
            # Run the agent
            result = self.app.invoke(inputs, config={"recursion_limit": 50})

            # Extract logs from messages and track in memory
            logs = []
            for msg in result["messages"]:
                if isinstance(msg, HumanMessage):
                    logs.append(f"User: {msg.content}")
                elif hasattr(msg, "tool_calls") and msg.tool_calls:
                    logs.append(f"Agent Action: {msg.tool_calls}")
                    if self.memory:
                        for tc in msg.tool_calls:
                            self.memory.add_tool_call(tc['name'], tc.get('args', {}))
                elif isinstance(msg, ToolMessage):
                    logs.append(f"Tool Result: {msg.content[:200]}...")
                    if self.memory:
                        self.memory.add_tool_result("tool", msg.content or "")
                else:
                    logs.append(f"Agent: {msg.content}")
                    if self.memory and msg.content:
                        self.memory.add_thought(msg.content)

            return {
                "logs": logs,
                "final_answer": result["messages"][-1].content
            }
        finally:
            if self.memory:
                self.memory.end_session()

    def run_streaming(self, mission_objective: str, print_output: bool = True):
        """
        Run agent with streaming output - see responses in real-time.
        Uses hierarchical memory to manage context and prevent overflow.
        """
        logger.info(f"Starting Mission (Streaming): {mission_objective}")

        # Initialize memory for this mission
        if self.memory:
            self.memory.start_mission(mission_objective)
            # Add memory context to the mission
            memory_context = self.memory.get_context_for_llm()
            if memory_context:
                enhanced_mission = f"{memory_context}\n\n---\nCURRENT MISSION:\n{mission_objective}"
            else:
                enhanced_mission = mission_objective
        else:
            enhanced_mission = mission_objective

        inputs = {"messages": [HumanMessage(content=enhanced_mission)]}
        logs = []
        final_content = ""

        try:
            # Stream the agent execution with high recursion limit for autonomous debugging
            for event in self.app.stream(inputs, config={"recursion_limit": 100}):
                for node_name, node_output in event.items():
                    if "messages" in node_output:
                        for msg in node_output["messages"]:
                            if hasattr(msg, "tool_calls") and msg.tool_calls:
                                # Agent decided to call a tool
                                for tc in msg.tool_calls:
                                    log_entry = f"🔧 Tool Call: {tc['name']}({json.dumps(tc['args'])[:100]}...)"
                                    logs.append(log_entry)
                                    if print_output:
                                        print(f"\n{log_entry}")

                                    # Track in memory
                                    if self.memory:
                                        self.memory.add_tool_call(tc['name'], tc['args'])

                            elif isinstance(msg, ToolMessage):
                                # Tool returned a result
                                result_preview = msg.content[:200] if msg.content else "empty"
                                log_entry = f"📋 Tool Result: {result_preview}..."
                                logs.append(log_entry)
                                if print_output:
                                    print(f"\n{log_entry}")

                                # Track in memory (with truncation)
                                if self.memory:
                                    tool_name = msg.name if hasattr(msg, 'name') else "unknown"
                                    self.memory.add_tool_result(tool_name, msg.content or "")

                            elif hasattr(msg, "content") and msg.content:
                                # Agent thinking/responding
                                final_content = msg.content
                                if print_output:
                                    print(f"\n💭 Agent: {msg.content[:500]}...")
                                logs.append(f"Agent: {msg.content[:200]}...")

                                # Track thoughts in memory
                                if self.memory:
                                    self.memory.add_thought(msg.content)

                    # Log memory stats periodically
                    if self.memory and print_output and len(logs) % 10 == 0:
                        stats = self.memory.get_stats()
                        logger.debug(f"Memory: {stats['total_tokens']} tokens, {stats['working_items']} items")

        finally:
            # End session and save to long-term memory
            if self.memory:
                self.memory.end_session()
                if print_output:
                    stats = self.memory.get_stats()
                    print(f"\n📊 Memory Stats: {stats}")

        return {
            "logs": logs,
            "final_answer": final_content
        }

    def index_project(self, directory: str) -> int:
        """Index a project directory for semantic search"""
        if not self.memory:
            logger.warning("Memory not enabled, cannot index project")
            return 0
        return self.memory.index_project(directory)

    def search_memory(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search indexed codebase/history"""
        if not self.memory:
            return []
        return self.memory.search_codebase(query, limit=limit)