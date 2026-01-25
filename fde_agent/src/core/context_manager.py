"""
Context Manager for FDE Agent

Three-layer context management system to prevent context overflow:
1. Smart Context Window - accurate token counting, priority-based selection
2. Semantic Indexing - vector store for code retrieval
3. Hierarchical Memory - working/short-term/long-term memory layers

Works with CWM's 131K context window.
"""

import json
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import deque
from datetime import datetime
import re


@dataclass
class ContextItem:
    """A single item in context with metadata"""
    content: str
    role: str  # system, user, assistant, tool
    priority: int  # Higher = more important (0-100)
    tokens: int
    timestamp: datetime = field(default_factory=datetime.now)
    tool_name: Optional[str] = None
    is_summary: bool = False

    def to_message(self) -> Dict[str, str]:
        return {"role": self.role, "content": self.content}


class TokenCounter:
    """Accurate token counting with fallback"""

    def __init__(self):
        self._tiktoken = None
        self._encoder = None
        self._load_tiktoken()

    def _load_tiktoken(self):
        """Try to load tiktoken for accurate counting"""
        try:
            import tiktoken
            self._tiktoken = tiktoken
            # Use cl100k_base (GPT-4/Claude-like tokenizer)
            self._encoder = tiktoken.get_encoding("cl100k_base")
        except ImportError:
            pass

    def count(self, text: str) -> int:
        """Count tokens in text"""
        if self._encoder:
            return len(self._encoder.encode(text))
        # Fallback: ~4 chars per token for English
        return len(text) // 4

    def count_messages(self, messages: List[Dict]) -> int:
        """Count tokens in a list of messages"""
        total = 0
        for msg in messages:
            # Account for message structure overhead (~4 tokens per message)
            total += 4
            total += self.count(msg.get("content", ""))
            if "tool_calls" in msg:
                total += self.count(json.dumps(msg["tool_calls"]))
        return total


class ContextSummarizer:
    """Summarizes context when it gets too long"""

    @staticmethod
    def summarize_tool_result(tool_name: str, result: str, max_length: int = 500) -> str:
        """Compress tool results while keeping key info"""
        if len(result) <= max_length:
            return result

        # For file reads, keep first and last portions
        if tool_name in ["read_file", "list_directory"]:
            half = max_length // 2
            return f"{result[:half]}\n...[truncated {len(result) - max_length} chars]...\n{result[-half:]}"

        # For other tools, just truncate with indicator
        return f"{result[:max_length]}...[truncated]"

    @staticmethod
    def summarize_conversation(messages: List[Dict], max_tokens: int = 500) -> str:
        """Create a summary of older conversation"""
        # Extract key actions and results
        actions = []
        for msg in messages:
            content = msg.get("content", "")
            role = msg.get("role", "")

            if role == "assistant" and "Action:" in content:
                # Extract tool calls
                match = re.search(r'Action:\s*(\w+)', content)
                if match:
                    actions.append(f"- Called {match.group(1)}")
            elif role == "tool":
                # Summarize tool results
                if "success" in content.lower() or "created" in content.lower():
                    actions.append("  → Success")
                elif "error" in content.lower() or "failed" in content.lower():
                    actions.append("  → Failed")

        if not actions:
            return "[Previous conversation with no significant actions]"

        summary = "Summary of previous actions:\n" + "\n".join(actions[-20:])  # Last 20 actions
        return summary


class ContextWindow:
    """
    Smart context window with priority-based management.

    Priority levels:
    - 100: System prompt (always included)
    - 90: Current task/user request
    - 80: Most recent assistant response
    - 70: Recent tool results (last 3)
    - 50: Older tool results
    - 30: Conversation history
    - 10: Summaries of old context
    """

    def __init__(
        self,
        max_tokens: int = 120000,  # CWM has 131K, leave room for response
        reserve_for_response: int = 8000,
        summarize_threshold: float = 0.8  # Start summarizing at 80% capacity
    ):
        self.max_tokens = max_tokens
        self.reserve = reserve_for_response
        self.working_limit = max_tokens - reserve_for_response
        self.summarize_threshold = summarize_threshold

        self.token_counter = TokenCounter()
        self.summarizer = ContextSummarizer()

        # Context storage
        self.items: List[ContextItem] = []
        self.current_tokens = 0

        # Statistics
        self.compressions = 0
        self.total_tokens_saved = 0

    def add(
        self,
        content: str,
        role: str,
        priority: int = 50,
        tool_name: Optional[str] = None
    ) -> ContextItem:
        """Add an item to context"""
        tokens = self.token_counter.count(content)

        item = ContextItem(
            content=content,
            role=role,
            priority=priority,
            tokens=tokens,
            tool_name=tool_name
        )

        self.items.append(item)
        self.current_tokens += tokens

        # Check if we need to compress
        if self.current_tokens > self.working_limit * self.summarize_threshold:
            self._compress()

        return item

    def add_system(self, content: str) -> ContextItem:
        """Add system message (highest priority)"""
        return self.add(content, "system", priority=100)

    def add_user(self, content: str) -> ContextItem:
        """Add user message"""
        return self.add(content, "user", priority=90)

    def add_assistant(self, content: str) -> ContextItem:
        """Add assistant response"""
        return self.add(content, "assistant", priority=80)

    def add_tool_result(self, tool_name: str, result: str) -> ContextItem:
        """Add tool result with automatic compression"""
        # Compress long tool results immediately
        compressed = self.summarizer.summarize_tool_result(tool_name, result)
        return self.add(compressed, "tool", priority=70, tool_name=tool_name)

    def _compress(self):
        """Compress context to stay within limits"""
        if not self.items:
            return

        # Sort by priority (keep high priority items)
        sorted_items = sorted(self.items, key=lambda x: (-x.priority, x.timestamp))

        # Find items to summarize (lowest priority, oldest)
        tokens_to_free = self.current_tokens - int(self.working_limit * 0.6)
        if tokens_to_free <= 0:
            return

        items_to_summarize = []
        tokens_freed = 0

        # Start from end (lowest priority)
        for item in reversed(sorted_items):
            if item.priority >= 80:  # Don't summarize high-priority items
                continue
            if item.is_summary:  # Don't re-summarize
                continue

            items_to_summarize.append(item)
            tokens_freed += item.tokens

            if tokens_freed >= tokens_to_free:
                break

        if not items_to_summarize:
            return

        # Create summary of items being removed
        messages_to_summarize = [item.to_message() for item in items_to_summarize]
        summary = self.summarizer.summarize_conversation(messages_to_summarize)

        # Remove old items
        for item in items_to_summarize:
            self.items.remove(item)
            self.current_tokens -= item.tokens

        # Add summary
        summary_tokens = self.token_counter.count(summary)
        summary_item = ContextItem(
            content=summary,
            role="system",
            priority=10,
            tokens=summary_tokens,
            is_summary=True
        )
        self.items.insert(1, summary_item)  # After system prompt
        self.current_tokens += summary_tokens

        # Update stats
        self.compressions += 1
        self.total_tokens_saved += tokens_freed - summary_tokens

    def get_messages(self) -> List[Dict]:
        """Get messages for LLM, sorted properly"""
        # Sort: system first, then by timestamp
        sorted_items = sorted(
            self.items,
            key=lambda x: (x.role != "system", x.timestamp)
        )
        return [item.to_message() for item in sorted_items]

    def get_token_usage(self) -> Dict[str, int]:
        """Get current token usage statistics"""
        return {
            "current": self.current_tokens,
            "limit": self.working_limit,
            "available": self.working_limit - self.current_tokens,
            "utilization_pct": int(100 * self.current_tokens / self.working_limit),
            "compressions": self.compressions,
            "tokens_saved": self.total_tokens_saved
        }

    def clear(self):
        """Clear all context except system prompt"""
        system_items = [i for i in self.items if i.role == "system" and i.priority == 100]
        self.items = system_items
        self.current_tokens = sum(i.tokens for i in self.items)


class SemanticIndex:
    """
    Layer 2: Semantic indexing for code retrieval.
    Uses simple embedding for now, can be upgraded to vector DB.
    """

    def __init__(self):
        self.file_cache: Dict[str, Dict] = {}  # path -> {content, hash, summary}
        self.symbol_index: Dict[str, List[str]] = {}  # symbol -> [file paths]

    def index_file(self, path: str, content: str):
        """Index a file's content and symbols"""
        content_hash = hashlib.md5(content.encode()).hexdigest()

        # Skip if unchanged
        if path in self.file_cache and self.file_cache[path]["hash"] == content_hash:
            return

        # Extract symbols (functions, classes)
        symbols = self._extract_symbols(content, path)

        # Create summary
        summary = self._summarize_file(content, path)

        self.file_cache[path] = {
            "content": content,
            "hash": content_hash,
            "summary": summary,
            "symbols": symbols
        }

        # Update symbol index
        for symbol in symbols:
            if symbol not in self.symbol_index:
                self.symbol_index[symbol] = []
            if path not in self.symbol_index[symbol]:
                self.symbol_index[symbol].append(path)

    def _extract_symbols(self, content: str, path: str) -> List[str]:
        """Extract function/class names from code"""
        symbols = []

        # Python patterns
        if path.endswith(".py"):
            # Functions
            for match in re.finditer(r'^def\s+(\w+)', content, re.MULTILINE):
                symbols.append(match.group(1))
            # Classes
            for match in re.finditer(r'^class\s+(\w+)', content, re.MULTILINE):
                symbols.append(match.group(1))

        # JavaScript/TypeScript patterns
        elif path.endswith((".js", ".ts", ".tsx", ".jsx")):
            # Functions
            for match in re.finditer(r'(?:function|const|let|var)\s+(\w+)', content):
                symbols.append(match.group(1))
            # Classes
            for match in re.finditer(r'class\s+(\w+)', content):
                symbols.append(match.group(1))

        return symbols

    def _summarize_file(self, content: str, path: str) -> str:
        """Create a brief summary of file contents"""
        lines = content.split('\n')

        # Get imports/requires
        imports = [l for l in lines[:30] if 'import' in l or 'require' in l][:5]

        # Get docstring if present
        docstring = ""
        if '"""' in content[:500]:
            match = re.search(r'"""(.+?)"""', content[:500], re.DOTALL)
            if match:
                docstring = match.group(1).strip()[:100]

        summary_parts = []
        if docstring:
            summary_parts.append(f"Purpose: {docstring}")
        if imports:
            summary_parts.append(f"Imports: {', '.join(imports[:3])}")
        summary_parts.append(f"Lines: {len(lines)}")

        return "; ".join(summary_parts)

    def find_symbol(self, symbol: str) -> List[str]:
        """Find files containing a symbol"""
        return self.symbol_index.get(symbol, [])

    def get_file_summary(self, path: str) -> Optional[str]:
        """Get summary of a cached file"""
        if path in self.file_cache:
            return self.file_cache[path]["summary"]
        return None

    def get_relevant_context(self, query: str, max_files: int = 3) -> List[Dict]:
        """Find files relevant to a query (simple keyword matching)"""
        query_terms = set(query.lower().split())
        scores = []

        for path, data in self.file_cache.items():
            # Score based on symbol matches and content keywords
            score = 0
            for symbol in data["symbols"]:
                if symbol.lower() in query_terms:
                    score += 10

            # Check summary
            summary_lower = data["summary"].lower()
            for term in query_terms:
                if term in summary_lower:
                    score += 2

            if score > 0:
                scores.append((path, score, data["summary"]))

        # Return top matches
        scores.sort(key=lambda x: -x[1])
        return [{"path": p, "score": s, "summary": sum} for p, s, sum in scores[:max_files]]


class HierarchicalMemory:
    """
    Layer 3: Three-tier memory system.

    - Working Memory: Current task, always in context
    - Short-term Memory: Recent file contents, tool results (retrieved as needed)
    - Long-term Memory: Summaries of completed tasks (compressed)
    """

    def __init__(self, working_size: int = 5, short_term_size: int = 20):
        self.working: deque = deque(maxlen=working_size)
        self.short_term: deque = deque(maxlen=short_term_size)
        self.long_term: List[Dict] = []

        self.current_task: Optional[str] = None
        self.task_history: List[Dict] = []

    def set_task(self, task: str):
        """Set the current task"""
        # Archive previous task if exists
        if self.current_task:
            self.task_history.append({
                "task": self.current_task,
                "completed": datetime.now().isoformat(),
                "actions": list(self.working)
            })

        self.current_task = task
        self.working.clear()

    def add_action(self, action: str, result: str):
        """Add an action to working memory"""
        self.working.append({
            "action": action,
            "result": result[:200],  # Truncate result
            "time": datetime.now().isoformat()
        })

    def add_to_short_term(self, key: str, value: Any):
        """Add to short-term memory"""
        self.short_term.append({
            "key": key,
            "value": value,
            "time": datetime.now().isoformat()
        })

    def recall_short_term(self, key: str) -> Optional[Any]:
        """Recall from short-term memory"""
        for item in reversed(self.short_term):
            if item["key"] == key:
                return item["value"]
        return None

    def archive_to_long_term(self, summary: str):
        """Archive current context to long-term memory"""
        self.long_term.append({
            "summary": summary,
            "task": self.current_task,
            "archived": datetime.now().isoformat()
        })

    def get_working_context(self) -> str:
        """Get working memory as context string"""
        if not self.current_task:
            return ""

        lines = [f"Current Task: {self.current_task}", "Recent Actions:"]
        for action in self.working:
            lines.append(f"  - {action['action']}: {action['result'][:50]}...")
        return "\n".join(lines)

    def get_long_term_summaries(self) -> str:
        """Get summaries from long-term memory"""
        if not self.long_term:
            return ""

        lines = ["Previous task summaries:"]
        for item in self.long_term[-5:]:  # Last 5 tasks
            lines.append(f"  - {item['task'][:50]}: {item['summary'][:100]}")
        return "\n".join(lines)


class FDEContextManager:
    """
    Main context manager combining all three layers.
    Use this in the FDE agent for intelligent context management.
    """

    def __init__(self, max_tokens: int = 120000):
        self.context_window = ContextWindow(max_tokens=max_tokens)
        self.semantic_index = SemanticIndex()
        self.memory = HierarchicalMemory()

    def set_system_prompt(self, prompt: str):
        """Set the system prompt"""
        self.context_window.add_system(prompt)

    def set_task(self, task: str):
        """Set current task"""
        self.memory.set_task(task)
        self.context_window.add_user(task)

    def add_user_message(self, message: str):
        """Add user message"""
        self.context_window.add_user(message)

    def add_assistant_response(self, response: str):
        """Add assistant response"""
        self.context_window.add_assistant(response)

    def add_tool_result(self, tool_name: str, args: Dict, result: str):
        """Add tool execution result"""
        # Add to context window
        self.context_window.add_tool_result(tool_name, result)

        # Add to working memory
        action_str = f"{tool_name}({json.dumps(args)[:50]})"
        self.memory.add_action(action_str, result[:200])

        # Index file contents
        if tool_name == "read_file" and "path" in args:
            self.semantic_index.index_file(args["path"], result)

    def get_messages_for_llm(self) -> List[Dict]:
        """Get optimized messages for LLM call"""
        messages = self.context_window.get_messages()

        # Inject working memory context if available
        working_context = self.memory.get_working_context()
        if working_context and messages:
            # Add after system prompt
            for i, msg in enumerate(messages):
                if msg["role"] == "system":
                    msg["content"] += f"\n\n{working_context}"
                    break

        return messages

    def get_relevant_files(self, query: str) -> List[Dict]:
        """Get files relevant to a query from semantic index"""
        return self.semantic_index.get_relevant_context(query)

    def get_stats(self) -> Dict:
        """Get context management statistics"""
        return {
            "token_usage": self.context_window.get_token_usage(),
            "files_indexed": len(self.semantic_index.file_cache),
            "symbols_indexed": len(self.semantic_index.symbol_index),
            "working_memory_items": len(self.memory.working),
            "long_term_items": len(self.memory.long_term)
        }

    def save_state(self, path: str):
        """Save context manager state to file"""
        state = {
            "memory": {
                "current_task": self.memory.current_task,
                "task_history": self.memory.task_history,
                "long_term": self.memory.long_term
            },
            "file_summaries": {
                path: data["summary"]
                for path, data in self.semantic_index.file_cache.items()
            }
        }
        with open(path, "w") as f:
            json.dump(state, f, indent=2)

    def load_state(self, path: str):
        """Load context manager state from file"""
        try:
            with open(path, "r") as f:
                state = json.load(f)

            self.memory.current_task = state["memory"]["current_task"]
            self.memory.task_history = state["memory"]["task_history"]
            self.memory.long_term = state["memory"]["long_term"]
        except FileNotFoundError:
            pass


# Convenience function
def create_context_manager(max_tokens: int = 120000) -> FDEContextManager:
    """Create a new context manager for FDE agent"""
    return FDEContextManager(max_tokens=max_tokens)


if __name__ == "__main__":
    # Quick test
    cm = create_context_manager()
    cm.set_system_prompt("You are a coding agent.")
    cm.set_task("Create a Python function to calculate fibonacci")

    # Simulate tool usage
    cm.add_assistant_response("I'll read the existing code first.\nAction: read_file\nAction Input: {\"path\": \"test.py\"}")
    cm.add_tool_result("read_file", {"path": "test.py"}, "def hello():\n    print('hello')")

    print("Messages:", cm.get_messages_for_llm())
    print("Stats:", cm.get_stats())
