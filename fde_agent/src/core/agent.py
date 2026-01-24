from typing import TypedDict, List, Dict, Any, Annotated, Callable
import operator
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage
from pydantic import BaseModel, Field
import json
import logging

# Toolkits
from langchain_community.agent_toolkits import FileManagementToolkit
from src.core.config import settings
from src.core.dependencies import deps
from src.core.llm import ChatCWM
from src.sandbox.manager import SandboxManager
from src.tools.sandbox_tool import run_in_sandbox
from src.tools.factory import spawn_new_tool
from src.tools.vision_tools import parse_screenshot, find_element_to_click, describe_screen

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FDE_Agent")

class FDEAgent:
    def __init__(self, cwm_url: str = settings.CWM_URL, minimal_tools: bool = False):
        # Initialize Tools
        self.minimal_tools = minimal_tools
        self.tools = self._init_tools()

        # The main brain - CWM on MI300X
        self.model = ChatCWM(
            base_url=cwm_url,
            model_name="facebook/cwm",
            temperature=0,
            max_tokens=2048,
            timeout=300.0  # Increased for complex tasks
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
            # File toolkit for basic file ops
            file_toolkit = FileManagementToolkit(root_dir="./")
            # Only add read/write file tools
            for tool in file_toolkit.get_tools():
                if tool.name in ["read_file", "write_file"]:
                    tools.append(tool)
            return tools

        # Full mode: All tools
        # 2. OS / Shell (Safe Sandbox Version)
        tools.append(run_in_sandbox)

        # 3. File System
        file_toolkit = FileManagementToolkit(root_dir="./")
        tools.extend(file_toolkit.get_tools())

        # 4. Vision Tools (UI Understanding)
        tools.append(parse_screenshot)
        tools.append(find_element_to_click)
        tools.append(describe_screen)

        return tools

    def run(self, mission_objective: str):
        """
        Kicks off the agent execution.
        """
        logger.info(f"Starting Mission: {mission_objective}")
        
        # Initial input for the ReAct agent
        inputs = {"messages": [HumanMessage(content=mission_objective)]}
        
        # Run the agent
        # We'll set a reasonable recursion limit (e.g. 50 steps)
        result = self.app.invoke(inputs, config={"recursion_limit": 50})
        
        # Extract logs from messages
        logs = []
        for msg in result["messages"]:
            if isinstance(msg, HumanMessage):
                logs.append(f"User: {msg.content}")
            elif hasattr(msg, "tool_calls") and msg.tool_calls:
                logs.append(f"Agent Action: {msg.tool_calls}")
            elif isinstance(msg, ToolMessage):
                logs.append(f"Tool Result: {msg.content[:200]}...") # Truncate long results
            else:
                logs.append(f"Agent: {msg.content}")

        return {
            "logs": logs,
            "final_answer": result["messages"][-1].content
        }

    def run_streaming(self, mission_objective: str, print_output: bool = True):
        """
        Run agent with streaming output - see responses in real-time.
        """
        logger.info(f"Starting Mission (Streaming): {mission_objective}")

        inputs = {"messages": [HumanMessage(content=mission_objective)]}
        logs = []
        final_content = ""

        # Stream the agent execution
        for event in self.app.stream(inputs, config={"recursion_limit": 25}):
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
                        elif isinstance(msg, ToolMessage):
                            # Tool returned a result
                            result_preview = msg.content[:200] if msg.content else "empty"
                            log_entry = f"📋 Tool Result: {result_preview}..."
                            logs.append(log_entry)
                            if print_output:
                                print(f"\n{log_entry}")
                        elif hasattr(msg, "content") and msg.content:
                            # Agent thinking/responding
                            final_content = msg.content
                            if print_output:
                                print(f"\n💭 Agent: {msg.content[:500]}...")
                            logs.append(f"Agent: {msg.content[:200]}...")

        return {
            "logs": logs,
            "final_answer": final_content
        }