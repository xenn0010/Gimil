"""
CWM LangChain Integration
Custom ChatModel that connects to CWM via vLLM OpenAI-compatible API
"""

from typing import Any, List, Optional, Iterator
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage, ToolMessage, AIMessageChunk
from langchain_core.outputs import ChatGeneration, ChatResult, ChatGenerationChunk
from pydantic import Field
import httpx
import json
import re


# Optimized prompt - minimal, direct, no verbose reasoning
TOOL_SYSTEM_PROMPT = """You are a coding assistant. Be CONCISE. No verbose thinking.

To use a tool:
Action: tool_name
Action Input: {"param": "value"}

When done:
Final Answer: [response]

Rules: JSON only for Action Input. One tool per turn."""


class ChatCWM(BaseChatModel):
    """
    LangChain ChatModel for Meta's Code World Model (CWM)
    Connects to vLLM server with OpenAI-compatible API
    """

    base_url: str = Field(default="http://165.245.133.196:8080")
    model_name: str = Field(default="facebook/cwm")
    temperature: float = Field(default=0.0)
    max_tokens: int = Field(default=2048)
    timeout: float = Field(default=300.0)

    @property
    def _llm_type(self) -> str:
        return "cwm"

    @property
    def _identifying_params(self) -> dict:
        return {
            "model_name": self.model_name,
            "base_url": self.base_url,
            "temperature": self.temperature,
        }

    def _convert_messages(self, messages: List[BaseMessage]) -> List[dict]:
        """Convert LangChain messages to OpenAI format"""
        converted = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                converted.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                converted.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                content = msg.content
                # Handle tool calls
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    converted.append({
                        "role": "assistant",
                        "content": content,
                        "tool_calls": [
                            {
                                "id": tc.get("id", f"call_{i}"),
                                "type": "function",
                                "function": {
                                    "name": tc["name"],
                                    "arguments": json.dumps(tc["args"]) if isinstance(tc["args"], dict) else tc["args"]
                                }
                            }
                            for i, tc in enumerate(msg.tool_calls)
                        ]
                    })
                else:
                    converted.append({"role": "assistant", "content": content})
            elif isinstance(msg, ToolMessage):
                converted.append({
                    "role": "tool",
                    "content": msg.content,
                    "tool_call_id": msg.tool_call_id
                })
            else:
                converted.append({"role": "user", "content": str(msg.content)})
        return converted

    def _parse_tool_calls(self, content: str) -> List[dict]:
        """
        Parse tool calls from CWM response.
        CWM outputs tool calls in various formats we need to extract.
        """
        tool_calls = []

        # Pattern 1: CWM's <tool: function> format
        # e.g., <tool: function>\nlist_directory(dir_path=".")\n</tool>
        tool_tag_pattern = r'<tool[^>]*>\s*(\w+)\s*\(([^)]*)\)\s*</tool>'
        for match in re.finditer(tool_tag_pattern, content, re.DOTALL):
            name, args_str = match.groups()
            args = self._parse_function_args(args_str)
            if args is not None:
                tool_calls.append({
                    "id": f"call_{len(tool_calls)}",
                    "name": name,
                    "args": args
                })

        if tool_calls:
            return tool_calls

        # Pattern 2: JSON tool call blocks
        json_pattern = r'```(?:json)?\s*(\{[^`]*"name"[^`]*\})\s*```'
        matches = re.findall(json_pattern, content, re.DOTALL)
        for match in matches:
            try:
                tc = json.loads(match)
                tool_calls.append({
                    "id": f"call_{len(tool_calls)}",
                    "name": tc.get("name", tc.get("function", "")),
                    "args": tc.get("arguments", tc.get("args", {}))
                })
            except json.JSONDecodeError:
                pass

        if tool_calls:
            return tool_calls

        # Pattern 3: Function call format - FUNCTION_NAME(args)
        # More flexible pattern that handles various arg formats
        func_pattern = r'\b(\w+)\s*\(([^)]*)\)'
        for match in re.finditer(func_pattern, content):
            name, args_str = match.groups()
            # Skip common Python builtins
            if name in ["print", "len", "str", "int", "dict", "list", "range", "type", "open", "if", "for", "while"]:
                continue
            args = self._parse_function_args(args_str)
            if args is not None:
                tool_calls.append({
                    "id": f"call_{len(tool_calls)}",
                    "name": name,
                    "args": args
                })
                break  # Only take first valid tool call

        if tool_calls:
            return tool_calls

        # Pattern 4: Action/Tool format commonly used in ReAct
        action_pattern = r'Action:\s*(\w+)\s*\n+Action Input:\s*(.+?)(?=\n\n|\nThought:|\nAction:|\nFinal Answer:|$)'
        for match in re.finditer(action_pattern, content, re.MULTILINE | re.DOTALL):
            name, args_str = match.groups()
            args_str = args_str.strip()
            try:
                args = json.loads(args_str) if args_str.startswith("{") else {"input": args_str}
                tool_calls.append({
                    "id": f"call_{len(tool_calls)}",
                    "name": name,
                    "args": args
                })
            except json.JSONDecodeError:
                tool_calls.append({
                    "id": f"call_{len(tool_calls)}",
                    "name": name,
                    "args": {"input": args_str}
                })

        return tool_calls

    def _parse_function_args(self, args_str: str) -> Optional[dict]:
        """Parse function arguments from various formats:
        - dir_path="." (Python kwargs)
        - dir_path: "." (TypeScript/JSON-like)
        - {"dir_path": "."} (JSON)
        """
        args_str = args_str.strip()
        if not args_str:
            return {}

        # Try JSON first
        if args_str.startswith("{"):
            try:
                return json.loads(args_str)
            except json.JSONDecodeError:
                pass

        args = {}

        # Pattern 1: Python-style kwargs: key="value" or key=value
        kwarg_pattern = r'(\w+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|(\S+))'
        for match in re.finditer(kwarg_pattern, args_str):
            key = match.group(1)
            value = match.group(2) or match.group(3) or match.group(4)
            try:
                args[key] = json.loads(value.lower() if value and value.lower() in ["true", "false"] else value)
            except (json.JSONDecodeError, AttributeError, TypeError):
                args[key] = value

        # Pattern 2: TypeScript/JSON-like: key: "value" or key: value
        if not args:
            ts_pattern = r'(\w+)\s*:\s*(?:"([^"]*)"|\'([^\']*)\'|(\S+))'
            for match in re.finditer(ts_pattern, args_str):
                key = match.group(1)
                value = match.group(2) or match.group(3) or match.group(4)
                # Clean trailing commas/parens
                if value:
                    value = value.rstrip(",)")
                try:
                    args[key] = json.loads(value.lower() if value and value.lower() in ["true", "false"] else value)
                except (json.JSONDecodeError, AttributeError, TypeError):
                    args[key] = value

        return args if args else None

    def _format_tools_for_prompt(self, tools: List[Any]) -> str:
        """Format tools into a compact prompt section for CWM"""
        lines = ["Tools:"]
        for tool in tools:
            if hasattr(tool, "name") and hasattr(tool, "description"):
                name = tool.name
                # Truncate description to 50 chars for efficiency
                desc = tool.description[:50].split('\n')[0]
                # Get parameter info - compact format
                params = ""
                if hasattr(tool, "args_schema"):
                    try:
                        schema = tool.args_schema.schema()
                        props = schema.get("properties", {})
                        if props:
                            params = ",".join(props.keys())
                    except Exception:
                        pass
                lines.append(f"{name}({params}): {desc}")
        return "\n".join(lines)

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Generate a response from CWM"""

        # Check if tools are bound (from bind_tools or passed directly)
        tools = kwargs.get("tools", getattr(self, "_bound_tools", []))

        converted_messages = self._convert_messages(messages)

        # If tools available, inject system prompt with tool descriptions
        if tools:
            tools_desc = self._format_tools_for_prompt(tools)
            system_content = f"{TOOL_SYSTEM_PROMPT}\n\n{tools_desc}"

            # Insert or prepend system message
            if converted_messages and converted_messages[0].get("role") == "system":
                converted_messages[0]["content"] = system_content + "\n\n" + converted_messages[0]["content"]
            else:
                converted_messages.insert(0, {"role": "system", "content": system_content})

        # Build request
        request_body = {
            "model": self.model_name,
            "messages": converted_messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        # Add stop sequences to cut off verbose reasoning early
        stop_sequences = stop or []
        # Stop after tool call or final answer to avoid rambling
        stop_sequences.extend(["\n\nThought:", "\nObservation:", "\n\nNote:"])
        request_body["stop"] = stop_sequences

        # Make request
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                f"{self.base_url}/v1/chat/completions",
                json=request_body
            )
            response.raise_for_status()
            data = response.json()

        # Extract response
        choice = data["choices"][0]
        content = choice["message"].get("content", "")

        # Check for tool calls in response
        tool_calls = []
        if "tool_calls" in choice["message"]:
            # Native tool calls from vLLM
            for tc in choice["message"]["tool_calls"]:
                tool_calls.append({
                    "id": tc["id"],
                    "name": tc["function"]["name"],
                    "args": json.loads(tc["function"]["arguments"]) if isinstance(tc["function"]["arguments"], str) else tc["function"]["arguments"]
                })
        else:
            # Parse tool calls from content
            tool_calls = self._parse_tool_calls(content)

        # Create AIMessage
        if tool_calls:
            message = AIMessage(content=content, tool_calls=tool_calls)
        else:
            message = AIMessage(content=content)

        generation = ChatGeneration(message=message)
        return ChatResult(generations=[generation])

    def bind_tools(self, tools: List[Any], **kwargs) -> "ChatCWM":
        """Bind tools to the model for function calling"""
        # Return a new instance with tools stored
        new_instance = ChatCWM(
            base_url=self.base_url,
            model_name=self.model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            timeout=self.timeout,
        )
        new_instance._bound_tools = tools
        return new_instance

    def _generate_with_tools(
        self,
        messages: List[BaseMessage],
        tools: List[Any],
        **kwargs
    ) -> ChatResult:
        """Generate with tools bound"""
        return self._generate(messages, tools=tools, **kwargs)

    def _stream(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        """Stream responses from CWM for real-time output"""

        tools = kwargs.get("tools", getattr(self, "_bound_tools", []))
        converted_messages = self._convert_messages(messages)

        # Inject tool system prompt if tools available
        if tools:
            tools_desc = self._format_tools_for_prompt(tools)
            system_content = f"{TOOL_SYSTEM_PROMPT}\n\n{tools_desc}"
            if converted_messages and converted_messages[0].get("role") == "system":
                converted_messages[0]["content"] = system_content + "\n\n" + converted_messages[0]["content"]
            else:
                converted_messages.insert(0, {"role": "system", "content": system_content})

        # Build streaming request
        request_body = {
            "model": self.model_name,
            "messages": converted_messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,  # Enable streaming
        }

        stop_sequences = stop or []
        stop_sequences.extend(["\n\nThought:", "\nObservation:", "\n\nNote:"])
        request_body["stop"] = stop_sequences

        # Stream response
        full_content = ""
        with httpx.Client(timeout=self.timeout) as client:
            with client.stream(
                "POST",
                f"{self.base_url}/v1/chat/completions",
                json=request_body
            ) as response:
                response.raise_for_status()

                for line in response.iter_lines():
                    if not line or line == "data: [DONE]":
                        continue

                    if line.startswith("data: "):
                        try:
                            data = json.loads(line[6:])
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")

                            if content:
                                full_content += content
                                chunk = ChatGenerationChunk(
                                    message=AIMessageChunk(content=content)
                                )
                                if run_manager:
                                    run_manager.on_llm_new_token(content)
                                yield chunk
                        except json.JSONDecodeError:
                            continue

        # After streaming completes, check for tool calls in full content
        tool_calls = self._parse_tool_calls(full_content)
        if tool_calls:
            # Yield final chunk with tool calls
            final_chunk = ChatGenerationChunk(
                message=AIMessageChunk(content="", tool_calls=tool_calls)
            )
            yield final_chunk
