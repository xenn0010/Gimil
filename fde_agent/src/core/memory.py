"""
Hierarchical Memory System for FDE Agent

Three-tier memory architecture:
- Tier 1: Working Memory (hot) - current context, recent tool calls
- Tier 2: Session Memory (warm) - summarized history, key findings
- Tier 3: Long-term Index (cold) - LanceDB vector store for codebase & history
"""

import os
import json
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path

import lancedb
from fastembed import TextEmbedding

# Token counter with tiktoken support for accuracy
class TokenCounter:
    """Accurate token counting with tiktoken fallback"""
    _instance = None
    _encoder = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        try:
            import tiktoken
            self._encoder = tiktoken.get_encoding("cl100k_base")
        except ImportError:
            self._encoder = None

    def count(self, text: str) -> int:
        """Count tokens accurately if tiktoken available, else estimate"""
        if not text:
            return 0
        if self._encoder:
            return len(self._encoder.encode(text))
        # Fallback: ~4 chars per token
        return len(text) // 4


_token_counter = None

def estimate_tokens(text: str) -> int:
    """Estimate tokens using tiktoken if available"""
    global _token_counter
    if _token_counter is None:
        _token_counter = TokenCounter()
    return _token_counter.count(text)

def truncate_to_tokens(text: str, max_tokens: int) -> str:
    """Truncate text to approximately max_tokens"""
    if not text:
        return text

    current_tokens = estimate_tokens(text)
    if current_tokens <= max_tokens:
        return text

    # Binary search for optimal truncation point
    low, high = 0, len(text)
    while low < high:
        mid = (low + high + 1) // 2
        if estimate_tokens(text[:mid]) <= max_tokens:
            low = mid
        else:
            high = mid - 1

    return text[:low] + "... [truncated]"


@dataclass
class MemoryItem:
    """A single item in memory"""
    content: str
    item_type: str  # "tool_call", "tool_result", "thought", "finding", "summary"
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    tokens: int = 0

    def __post_init__(self):
        self.tokens = estimate_tokens(self.content)


class WorkingMemory:
    """
    Tier 1: Hot memory - current conversation context
    Keeps last N tool calls and results within token budget
    """

    def __init__(self, token_budget: int = 8000, max_items: int = 10):
        self.token_budget = token_budget
        self.max_items = max_items
        self.items: List[MemoryItem] = []
        self.mission: str = ""
        self.active_files: Dict[str, str] = {}  # path -> content being edited

    def add(self, content: str, item_type: str, metadata: Dict[str, Any] = None):
        """Add item to working memory, evicting old items if over budget"""
        item = MemoryItem(
            content=content,
            item_type=item_type,
            metadata=metadata or {}
        )
        self.items.append(item)
        self._enforce_limits()

    def _enforce_limits(self):
        """Evict oldest items to stay within budget"""
        # First, enforce max items
        while len(self.items) > self.max_items:
            self.items.pop(0)

        # Then enforce token budget
        while self.total_tokens > self.token_budget and len(self.items) > 2:
            self.items.pop(0)

    @property
    def total_tokens(self) -> int:
        return sum(item.tokens for item in self.items)

    def set_mission(self, mission: str):
        self.mission = mission

    def track_file(self, path: str, content: str):
        """Track a file being actively edited"""
        # Only keep first 2000 chars to save context
        self.active_files[path] = content[:8000]

    def untrack_file(self, path: str):
        if path in self.active_files:
            del self.active_files[path]

    def get_context(self) -> str:
        """Get working memory as context string"""
        parts = []

        if self.mission:
            parts.append(f"MISSION: {self.mission}\n")

        if self.active_files:
            parts.append("ACTIVE FILES:")
            for path, content in self.active_files.items():
                parts.append(f"  {path}: {len(content)} chars tracked")

        if self.items:
            parts.append("\nRECENT ACTIONS:")
            for item in self.items[-5:]:  # Last 5 items
                prefix = {"tool_call": "🔧", "tool_result": "📋", "thought": "💭", "finding": "💡"}.get(item.item_type, "•")
                content_preview = item.content[:200] + "..." if len(item.content) > 200 else item.content
                parts.append(f"{prefix} [{item.item_type}] {content_preview}")

        return "\n".join(parts)

    def get_evicted_items(self) -> List[MemoryItem]:
        """Get items that were evicted (for summarization)"""
        # This is called before eviction to capture what's being removed
        if len(self.items) <= self.max_items and self.total_tokens <= self.token_budget:
            return []

        evicted = []
        items_copy = self.items.copy()

        while len(items_copy) > self.max_items:
            evicted.append(items_copy.pop(0))

        total = sum(i.tokens for i in items_copy)
        while total > self.token_budget and len(items_copy) > 2:
            evicted.append(items_copy.pop(0))
            total = sum(i.tokens for i in items_copy)

        return evicted

    def clear(self):
        self.items = []
        self.active_files = {}


class SessionMemory:
    """
    Tier 2: Warm memory - summarized history from current session
    Stores key findings and compressed earlier conversation
    """

    def __init__(self, token_budget: int = 4000):
        self.token_budget = token_budget
        self.summaries: List[str] = []
        self.findings: List[str] = []  # Key discoveries
        self.files_accessed: List[str] = []  # Just paths, not contents

    def add_summary(self, summary: str):
        """Add a summary of evicted working memory"""
        self.summaries.append(summary)
        self._enforce_budget()

    def add_finding(self, finding: str):
        """Add a key finding/discovery"""
        self.findings.append(finding)

    def record_file_access(self, path: str):
        """Record that a file was accessed"""
        if path not in self.files_accessed:
            self.files_accessed.append(path)

    def _enforce_budget(self):
        """Keep summaries within budget by merging old ones"""
        total = sum(estimate_tokens(s) for s in self.summaries)
        while total > self.token_budget and len(self.summaries) > 1:
            # Merge two oldest summaries
            old1 = self.summaries.pop(0)
            old2 = self.summaries.pop(0)
            merged = f"Earlier: {old1[:500]}... Then: {old2[:500]}..."
            self.summaries.insert(0, merged)
            total = sum(estimate_tokens(s) for s in self.summaries)

    @property
    def total_tokens(self) -> int:
        return (
            sum(estimate_tokens(s) for s in self.summaries) +
            sum(estimate_tokens(f) for f in self.findings)
        )

    def get_context(self) -> str:
        """Get session memory as context string"""
        parts = []

        if self.summaries:
            parts.append("SESSION HISTORY:")
            for s in self.summaries[-3:]:  # Last 3 summaries
                parts.append(f"  • {s[:300]}...")

        if self.findings:
            parts.append("\nKEY FINDINGS:")
            for f in self.findings[-5:]:  # Last 5 findings
                parts.append(f"  💡 {f}")

        if self.files_accessed:
            parts.append(f"\nFILES ACCESSED THIS SESSION: {len(self.files_accessed)} files")
            parts.append(f"  Recent: {', '.join(self.files_accessed[-10:])}")

        return "\n".join(parts)

    def clear(self):
        self.summaries = []
        self.findings = []
        self.files_accessed = []


class LongTermMemory:
    """
    Tier 3: Cold memory - LanceDB vector store
    Indexes codebase, stores session summaries, learned patterns
    """

    def __init__(self, db_path: str = ".fde_memory"):
        self.db_path = db_path
        self.db = lancedb.connect(db_path)
        self._embedding_model = None
        self._init_tables()

    @property
    def embedding_model(self):
        """Lazy load embedding model"""
        if self._embedding_model is None:
            self._embedding_model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
        return self._embedding_model

    def _init_tables(self):
        """Initialize LanceDB tables if they don't exist"""
        # Check existing tables
        existing = self.db.table_names()

        # Code index table
        if "code_index" not in existing:
            self.db.create_table("code_index", data=[{
                "id": "init",
                "path": "",
                "content": "",
                "chunk_type": "init",
                "vector": [0.0] * 384,  # bge-small-en-v1.5 dimension
                "metadata": "{}"
            }], mode="overwrite")

        # Session history table
        if "sessions" not in existing:
            self.db.create_table("sessions", data=[{
                "id": "init",
                "timestamp": datetime.utcnow().isoformat(),
                "mission": "",
                "summary": "",
                "vector": [0.0] * 384,
                "findings": "[]"
            }], mode="overwrite")

    def _embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts"""
        embeddings = list(self.embedding_model.embed(texts))
        return [e.tolist() for e in embeddings]

    def _hash_content(self, content: str) -> str:
        """Generate hash for content deduplication"""
        return hashlib.md5(content.encode()).hexdigest()[:16]

    def index_file(self, path: str, content: str):
        """Index a file's content for retrieval"""
        table = self.db.open_table("code_index")

        # Chunk the content (by functions/classes or fixed size)
        chunks = self._chunk_content(content, path)

        records = []
        for i, chunk in enumerate(chunks):
            chunk_id = f"{self._hash_content(path)}_{i}"
            embedding = self._embed([chunk])[0]
            records.append({
                "id": chunk_id,
                "path": path,
                "content": chunk[:2000],  # Limit stored content
                "chunk_type": "code",
                "vector": embedding,
                "metadata": json.dumps({"chunk_index": i, "total_chunks": len(chunks)})
            })

        if records:
            table.add(records)

    def _chunk_content(self, content: str, path: str) -> List[str]:
        """Split content into meaningful chunks"""
        # Simple chunking: split by double newlines or fixed size
        max_chunk = 1000  # chars

        # Try to split by logical boundaries
        if path.endswith(".py"):
            # Split Python by function/class definitions
            import re
            pattern = r'((?:def |class |async def )[^\n]+(?:\n(?:    [^\n]*)?)*)'
            matches = re.findall(pattern, content)
            if matches:
                return [m[:max_chunk] for m in matches if len(m.strip()) > 50]

        # Fallback: split by paragraphs or fixed size
        paragraphs = content.split("\n\n")
        chunks = []
        current = ""

        for para in paragraphs:
            if len(current) + len(para) < max_chunk:
                current += para + "\n\n"
            else:
                if current:
                    chunks.append(current.strip())
                current = para + "\n\n"

        if current:
            chunks.append(current.strip())

        # If still too few chunks, split by fixed size
        if len(chunks) <= 1 and len(content) > max_chunk:
            chunks = [content[i:i+max_chunk] for i in range(0, len(content), max_chunk)]

        return chunks if chunks else [content[:max_chunk]]

    def search(self, query: str, limit: int = 5, table: str = "code_index") -> List[Dict[str, Any]]:
        """Search for relevant content"""
        try:
            tbl = self.db.open_table(table)
            query_embedding = self._embed([query])[0]

            results = tbl.search(query_embedding).limit(limit).to_list()
            return [
                {
                    "path": r.get("path", ""),
                    "content": r.get("content", ""),
                    "score": r.get("_distance", 0),
                    "metadata": json.loads(r.get("metadata", "{}"))
                }
                for r in results
                if r.get("id") != "init"  # Skip init record
            ]
        except Exception as e:
            print(f"Search error: {e}")
            return []

    def save_session(self, mission: str, summary: str, findings: List[str]):
        """Save session summary to long-term memory"""
        table = self.db.open_table("sessions")

        session_text = f"{mission}\n{summary}\n{' '.join(findings)}"
        embedding = self._embed([session_text])[0]

        table.add([{
            "id": self._hash_content(f"{mission}_{datetime.utcnow().isoformat()}"),
            "timestamp": datetime.utcnow().isoformat(),
            "mission": mission,
            "summary": summary[:2000],
            "vector": embedding,
            "findings": json.dumps(findings)
        }])

    def get_relevant_history(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Get relevant past sessions"""
        return self.search(query, limit=limit, table="sessions")

    def index_directory(self, directory: str, extensions: List[str] = None):
        """Index all files in a directory"""
        if extensions is None:
            extensions = [".py", ".js", ".ts", ".md", ".txt", ".json"]

        path = Path(directory)
        indexed = 0

        for ext in extensions:
            for file_path in path.rglob(f"*{ext}"):
                try:
                    content = file_path.read_text(errors='ignore')
                    if len(content) > 100:  # Skip tiny files
                        self.index_file(str(file_path), content)
                        indexed += 1
                except Exception as e:
                    continue

        return indexed


class ContextCompressor:
    """
    Smart context compression for preventing context overflow.
    Uses priority-based selection and intelligent summarization.
    """

    # Priority levels (higher = more important, kept longer)
    PRIORITY_SYSTEM = 100
    PRIORITY_CURRENT_TASK = 90
    PRIORITY_RECENT_ACTION = 80
    PRIORITY_RECENT_RESULT = 70
    PRIORITY_OLD_ACTION = 40
    PRIORITY_SUMMARY = 20

    def __init__(self, max_context_tokens: int = 100000):
        """
        Args:
            max_context_tokens: Maximum tokens for context (CWM has 131K, leave room for response)
        """
        self.max_tokens = max_context_tokens
        self.compression_threshold = 0.75  # Compress at 75% capacity

    def should_compress(self, current_tokens: int) -> bool:
        """Check if compression is needed"""
        return current_tokens > self.max_tokens * self.compression_threshold

    def compress_tool_result(self, tool_name: str, result: str, importance: str = "normal") -> str:
        """
        Intelligently compress tool results based on type and importance.

        Args:
            tool_name: Name of the tool that produced the result
            result: Raw result string
            importance: "high" for results we need to keep, "normal" for compressible

        Returns:
            Compressed result string
        """
        if not result:
            return result

        # Define max lengths by tool type
        max_lengths = {
            "high": 4000,
            "normal": 1500,
            "low": 500
        }
        max_len = max_lengths.get(importance, 1500)

        if len(result) <= max_len:
            return result

        # File reads: keep structure visible
        if tool_name in ["read_file", "list_directory"]:
            # Keep beginning (imports/declarations) and end (main logic)
            third = max_len // 3
            return (
                result[:third] +
                f"\n\n... [{len(result) - max_len} chars omitted] ...\n\n" +
                result[-third:]
            )

        # Git operations: keep summary
        if tool_name.startswith("git_"):
            lines = result.split('\n')
            if len(lines) > 30:
                return '\n'.join(lines[:15] + ['...', f'({len(lines) - 30} lines omitted)', '...'] + lines[-15:])

        # HTTP responses: extract key data
        if tool_name in ["http_get", "http_post", "curl_command"]:
            # Try to find JSON and keep structure
            import re
            json_match = re.search(r'\{.*\}', result, re.DOTALL)
            if json_match and len(json_match.group()) > 100:
                return f"Response data: {result[:max_len]}... [truncated]"

        # Default: truncate with indicator
        return result[:max_len] + f"... [truncated from {len(result)} chars]"

    def create_summary(self, items: List['MemoryItem']) -> str:
        """
        Create a concise summary of memory items being evicted.

        This is called when working memory overflows.
        """
        if not items:
            return ""

        # Group by type
        tool_calls = []
        results = []
        thoughts = []

        for item in items:
            if item.item_type == "tool_call":
                tool_name = item.metadata.get("tool_name", "unknown")
                tool_calls.append(tool_name)
            elif item.item_type == "tool_result":
                # Extract key outcomes
                content_lower = item.content.lower()
                if "error" in content_lower or "failed" in content_lower:
                    results.append(f"❌ {item.metadata.get('tool_name', 'tool')} failed")
                elif "success" in content_lower or "created" in content_lower:
                    results.append(f"✓ {item.metadata.get('tool_name', 'tool')} succeeded")
            elif item.item_type == "thought":
                # Keep first significant thought
                if len(item.content) > 20 and not thoughts:
                    thoughts.append(item.content[:100])

        summary_parts = []

        if tool_calls:
            # Dedupe and count
            from collections import Counter
            counts = Counter(tool_calls)
            tools_str = ", ".join(f"{t}({c}x)" if c > 1 else t for t, c in counts.most_common(5))
            summary_parts.append(f"Tools used: {tools_str}")

        if results:
            summary_parts.append(" | ".join(results[:5]))

        if thoughts:
            summary_parts.append(f"Thinking: {thoughts[0]}...")

        return " | ".join(summary_parts) if summary_parts else "Earlier actions completed"


class HierarchicalMemory:
    """
    Main memory manager combining all three tiers.
    Now with smart context compression to prevent overflow.
    """

    def __init__(
        self,
        working_budget: int = 8000,
        session_budget: int = 4000,
        db_path: str = ".fde_memory",
        max_context_tokens: int = 100000  # CWM has 131K, leave room
    ):
        self.working = WorkingMemory(token_budget=working_budget)
        self.session = SessionMemory(token_budget=session_budget)
        self.longterm = LongTermMemory(db_path=db_path)
        self.compressor = ContextCompressor(max_context_tokens=max_context_tokens)

        # Use compressor for summarization
        self._summarize = self.compressor.create_summary

    def start_mission(self, mission: str):
        """Initialize memory for a new mission"""
        self.working.set_mission(mission)

        # Search for relevant past context
        relevant = self.longterm.search(mission, limit=3)
        if relevant:
            context = "Relevant past work:\n"
            for r in relevant:
                context += f"  - {r['path']}: {r['content'][:100]}...\n"
            self.session.add_finding(context)

    def add_tool_call(self, tool_name: str, args: Dict[str, Any]):
        """Record a tool call"""
        content = f"{tool_name}({json.dumps(args)[:200]})"
        self.working.add(content, "tool_call", {"tool_name": tool_name})

    def add_tool_result(self, tool_name: str, result: str):
        """Record a tool result with smart compression"""
        # Use smart compression based on tool type
        compressed = self.compressor.compress_tool_result(tool_name, result)
        self.working.add(compressed, "tool_result", {"tool_name": tool_name})

        # Track file accesses
        if tool_name in ["read_file", "write_file", "edit_file"]:
            # Try to extract path from result
            if "path" in result.lower() or "/" in result:
                parts = result.split()
                for p in parts:
                    if "/" in p and not p.startswith("http"):
                        self.session.record_file_access(p.strip("'\""))
                        break

        # Check if we need to evict and summarize
        self._maybe_evict()

    def add_thought(self, thought: str):
        """Record agent thinking"""
        self.working.add(thought[:500], "thought")

    def add_finding(self, finding: str):
        """Record a key finding"""
        self.session.add_finding(finding)

    def _maybe_evict(self):
        """Check if eviction is needed and summarize"""
        evicted = self.working.get_evicted_items()
        if evicted:
            summary = self._summarize(evicted)
            self.session.add_summary(summary)

    def get_context_for_llm(self) -> str:
        """Get combined context to inject into LLM prompt"""
        parts = []

        # Session context (warm)
        session_ctx = self.session.get_context()
        if session_ctx:
            parts.append("=== SESSION CONTEXT ===")
            parts.append(session_ctx)

        # Working context (hot)
        working_ctx = self.working.get_context()
        if working_ctx:
            parts.append("\n=== CURRENT CONTEXT ===")
            parts.append(working_ctx)

        return "\n".join(parts)

    def search_codebase(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search indexed codebase for relevant content"""
        return self.longterm.search(query, limit=limit)

    def end_session(self):
        """End session and save to long-term memory"""
        if self.working.mission:
            self.longterm.save_session(
                mission=self.working.mission,
                summary=self.session.get_context(),
                findings=self.session.findings
            )

        self.working.clear()
        self.session.clear()

    def index_project(self, directory: str) -> int:
        """Index a project directory for retrieval"""
        return self.longterm.index_directory(directory)

    @property
    def total_tokens(self) -> int:
        """Total tokens currently in hot + warm memory"""
        return self.working.total_tokens + self.session.total_tokens

    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics"""
        return {
            "working_tokens": self.working.total_tokens,
            "working_items": len(self.working.items),
            "session_tokens": self.session.total_tokens,
            "session_summaries": len(self.session.summaries),
            "session_findings": len(self.session.findings),
            "files_accessed": len(self.session.files_accessed),
            "total_tokens": self.total_tokens
        }
