"""
Tool Validator for FDE Agent

Prevents:
- Hallucinated tool names (like "media")
- Invalid argument types
- Repeated failed actions

Provides:
- Fuzzy matching for typos
- Argument schema validation
- Tool suggestions
"""

from typing import Dict, List, Any, Optional, Tuple
from difflib import SequenceMatcher
import json
import logging

logger = logging.getLogger("ToolValidator")


class ToolValidator:
    """
    Validates tool calls before execution.
    Prevents hallucinated tools and invalid arguments.
    """

    def __init__(self, tools: List[Any]):
        """Initialize with list of available tools."""
        self.tools = tools
        self.tool_registry: Dict[str, Any] = {}
        self.tool_schemas: Dict[str, Dict] = {}
        self._build_registry()

    def _build_registry(self):
        """Build tool name registry and extract schemas."""
        for tool in self.tools:
            name = getattr(tool, 'name', getattr(tool, '__name__', str(tool)))
            self.tool_registry[name] = tool

            # Extract argument schema if available
            if hasattr(tool, 'args_schema'):
                try:
                    schema = tool.args_schema.schema()
                    self.tool_schemas[name] = schema.get('properties', {})
                except Exception:
                    self.tool_schemas[name] = {}
            else:
                self.tool_schemas[name] = {}

        logger.info(f"Registered {len(self.tool_registry)} tools")

    def get_valid_tools(self) -> List[str]:
        """Return list of all valid tool names."""
        return list(self.tool_registry.keys())

    def is_valid_tool(self, name: str) -> bool:
        """Check if tool name is valid."""
        return name in self.tool_registry

    def find_similar_tools(self, name: str, threshold: float = 0.6) -> List[Tuple[str, float]]:
        """
        Find tools with similar names (for typo correction).
        Returns list of (tool_name, similarity_score) tuples.
        """
        similar = []
        for valid_name in self.tool_registry.keys():
            ratio = SequenceMatcher(None, name.lower(), valid_name.lower()).ratio()
            if ratio >= threshold:
                similar.append((valid_name, ratio))

        # Sort by similarity (highest first)
        similar.sort(key=lambda x: x[1], reverse=True)
        return similar[:3]  # Top 3 suggestions

    def validate_tool_call(self, name: str, args: Dict[str, Any]) -> Tuple[bool, str, Optional[Dict]]:
        """
        Validate a tool call before execution.

        Returns:
            (is_valid, message, corrected_call)
            - is_valid: Whether the call is valid
            - message: Error/warning message
            - corrected_call: Suggested correction if invalid
        """
        # Check if tool exists
        if not self.is_valid_tool(name):
            similar = self.find_similar_tools(name)
            if similar:
                best_match, score = similar[0]
                suggestion = f"Did you mean '{best_match}'? (similarity: {score:.0%})"
                return False, f"Unknown tool '{name}'. {suggestion}", {"name": best_match, "args": args}
            else:
                valid_tools = ", ".join(sorted(self.tool_registry.keys())[:10])
                return False, f"Unknown tool '{name}'. Available tools include: {valid_tools}...", None

        # Validate arguments
        schema = self.tool_schemas.get(name, {})
        if schema:
            validation_errors = self._validate_args(args, schema)
            if validation_errors:
                return False, f"Invalid arguments for '{name}': {'; '.join(validation_errors)}", None

        return True, "Valid", None

    def _validate_args(self, args: Dict[str, Any], schema: Dict) -> List[str]:
        """Validate arguments against schema."""
        errors = []

        # Check for required fields
        required = schema.get('required', [])
        for field in required:
            if field not in args:
                errors.append(f"Missing required argument '{field}'")

        # Check argument types
        for arg_name, arg_value in args.items():
            if arg_name in schema:
                expected_type = schema[arg_name].get('type')
                if expected_type:
                    if not self._check_type(arg_value, expected_type):
                        errors.append(f"Argument '{arg_name}' should be {expected_type}, got {type(arg_value).__name__}")

        return errors

    def _check_type(self, value: Any, expected: str) -> bool:
        """Check if value matches expected type."""
        type_map = {
            'string': str,
            'integer': int,
            'number': (int, float),
            'boolean': bool,
            'array': list,
            'object': dict,
        }
        expected_type = type_map.get(expected)
        if expected_type:
            return isinstance(value, expected_type)
        return True  # Unknown type, allow

    def get_tool(self, name: str) -> Optional[Any]:
        """Get tool by name."""
        return self.tool_registry.get(name)

    def format_tool_list(self, max_tools: int = 50) -> str:
        """Format tool list for LLM prompt."""
        lines = []
        for name, tool in list(self.tool_registry.items())[:max_tools]:
            desc = getattr(tool, 'description', '')[:60]
            lines.append(f"- {name}: {desc}")
        return "\n".join(lines)


class LoopDetector:
    """
    Detects and prevents action loops.
    Tracks recent actions and suggests alternatives when stuck.
    """

    def __init__(self, max_history: int = 20, repeat_threshold: int = 3):
        """
        Initialize loop detector.

        Args:
            max_history: Maximum actions to track
            repeat_threshold: Number of repeats before triggering loop detection
        """
        self.max_history = max_history
        self.repeat_threshold = repeat_threshold
        self.action_history: List[Dict] = []
        self.failed_actions: List[Dict] = []

    def record_action(self, tool_name: str, args: Dict, result: str, success: bool):
        """Record an action and its result."""
        action = {
            "tool": tool_name,
            "args": json.dumps(args, sort_keys=True),
            "result": result[:200],  # Truncate
            "success": success
        }

        self.action_history.append(action)
        if len(self.action_history) > self.max_history:
            self.action_history.pop(0)

        if not success:
            self.failed_actions.append(action)
            if len(self.failed_actions) > self.max_history:
                self.failed_actions.pop(0)

    def _action_signature(self, tool_name: str, args: Dict) -> str:
        """Create unique signature for an action."""
        return f"{tool_name}:{json.dumps(args, sort_keys=True)}"

    def is_loop(self, tool_name: str, args: Dict) -> Tuple[bool, str]:
        """
        Check if this action would create a loop.

        Returns:
            (is_loop, message)
        """
        signature = self._action_signature(tool_name, args)

        # Count recent occurrences
        recent_count = 0
        for action in self.action_history[-10:]:  # Check last 10
            action_sig = f"{action['tool']}:{action['args']}"
            if action_sig == signature:
                recent_count += 1

        if recent_count >= self.repeat_threshold:
            # Find what failed
            last_result = None
            for action in reversed(self.action_history):
                if f"{action['tool']}:{action['args']}" == signature:
                    last_result = action['result']
                    break

            return True, f"Loop detected: '{tool_name}' called {recent_count} times with same args. Last result: {last_result}"

        return False, ""

    def has_failed_before(self, tool_name: str, args: Dict) -> Tuple[bool, str]:
        """Check if this exact action failed before."""
        signature = self._action_signature(tool_name, args)

        for action in self.failed_actions:
            if f"{action['tool']}:{action['args']}" == signature:
                return True, f"This action failed before: {action['result']}"

        return False, ""

    def suggest_alternative(self, tool_name: str, failed_reason: str) -> str:
        """Suggest alternative approaches when stuck."""
        suggestions = {
            "media": "Use 'write_file' to add CSS media queries directly, or 'edit_file' to modify existing CSS.",
            "write": "Use 'write_file' for creating files.",
            "read": "Use 'read_file' for reading files.",
            "run": "Use 'run_python', 'run_node', or 'run_in_sandbox' for executing code.",
            "click": "Use 'click_at' or 'browser_click_element' for clicking.",
            "type": "Use 'type_text' for keyboard input.",
            "screenshot": "Use 'take_screenshot' for capturing screen.",
        }

        for key, suggestion in suggestions.items():
            if key in tool_name.lower():
                return suggestion

        return "Try a different approach. Check available tools with their exact names."

    def get_loop_summary(self) -> Dict[str, int]:
        """Get summary of repeated actions."""
        counts = {}
        for action in self.action_history:
            key = action['tool']
            counts[key] = counts.get(key, 0) + 1
        return counts

    def clear(self):
        """Clear action history."""
        self.action_history.clear()
        self.failed_actions.clear()


class ValidatedToolExecutor:
    """
    Combines ToolValidator and LoopDetector for safe tool execution.
    """

    def __init__(self, tools: List[Any]):
        self.validator = ToolValidator(tools)
        self.loop_detector = LoopDetector()

    def execute(self, tool_name: str, args: Dict) -> Tuple[str, bool]:
        """
        Execute a tool with validation and loop detection.

        Returns:
            (result, success)
        """
        # 1. Validate tool
        is_valid, message, correction = self.validator.validate_tool_call(tool_name, args)

        if not is_valid:
            if correction:
                # Auto-correct and retry
                logger.warning(f"Auto-correcting: {tool_name} -> {correction['name']}")
                tool_name = correction['name']
                args = correction['args']
            else:
                self.loop_detector.record_action(tool_name, args, message, success=False)
                return message, False

        # 2. Check for loops
        is_loop, loop_msg = self.loop_detector.is_loop(tool_name, args)
        if is_loop:
            suggestion = self.loop_detector.suggest_alternative(tool_name, loop_msg)
            return f"{loop_msg}\n\nSuggestion: {suggestion}", False

        # 3. Check if failed before
        failed_before, fail_msg = self.loop_detector.has_failed_before(tool_name, args)
        if failed_before:
            suggestion = self.loop_detector.suggest_alternative(tool_name, fail_msg)
            return f"Warning: {fail_msg}\n\nSuggestion: {suggestion}", False

        # 4. Execute tool
        tool = self.validator.get_tool(tool_name)
        try:
            if hasattr(tool, 'invoke'):
                result = tool.invoke(args)
            else:
                result = tool(**args)

            result_str = str(result)
            success = not result_str.lower().startswith('error')

            self.loop_detector.record_action(tool_name, args, result_str, success)
            return result_str, success

        except Exception as e:
            error_msg = f"Error executing {tool_name}: {str(e)}"
            self.loop_detector.record_action(tool_name, args, error_msg, success=False)
            return error_msg, False

    def get_stats(self) -> Dict:
        """Get execution statistics."""
        history = self.loop_detector.action_history
        total = len(history)
        successes = sum(1 for a in history if a['success'])
        failures = total - successes

        return {
            "total_actions": total,
            "successes": successes,
            "failures": failures,
            "success_rate": f"{(successes/total*100):.1f}%" if total > 0 else "N/A",
            "loop_summary": self.loop_detector.get_loop_summary()
        }
