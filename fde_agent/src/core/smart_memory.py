"""
Smart Memory System for FDE Agent
Properly utilizes the full 131K context window with intelligent retrieval.

Key improvements over basic memory:
1. Active retrieval - queries memory before EVERY LLM call
2. Relevance scoring - prioritizes most relevant context
3. Deduplication - doesn't re-read files already in memory
4. Loop detection - recognizes repeated failures
5. Cross-session learning - uses past mission knowledge
6. Dynamic context building - fills context based on current need
"""

import os
import json
import hashlib
import re
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from pathlib import Path
from collections import defaultdict

import lancedb
from fastembed import TextEmbedding


# =============================================================================
# CONSTANTS
# =============================================================================

MAX_CONTEXT_TOKENS = 131072  # CWM's full context window
RESERVED_FOR_RESPONSE = 8000  # Leave room for model output
SYSTEM_PROMPT_TOKENS = 2000  # Approximate system prompt size
AVAILABLE_CONTEXT = MAX_CONTEXT_TOKENS - RESERVED_FOR_RESPONSE - SYSTEM_PROMPT_TOKENS

# Context allocation strategy (fills ~121K tokens)
CONTEXT_ALLOCATION = {
    "mission": 1000,           # Current mission description
    "past_sessions": 8000,     # Relevant past session summaries
    "codebase_context": 40000, # Relevant code from index
    "file_cache": 50000,       # Recently read files (full content)
    "working_memory": 15000,   # Recent tool calls/results
    "findings": 5000,          # Key discoveries this session
    "error_history": 2000,     # Failed attempts (to avoid repeating)
}


def estimate_tokens(text: str) -> int:
    """Estimate token count (roughly 4 chars per token)"""
    return len(text) // 4


def truncate_to_tokens(text: str, max_tokens: int) -> str:
    """Truncate text to fit token budget"""
    max_chars = max_tokens * 4
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n... [truncated]"


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class FileCache:
    """Cached file content with metadata"""
    path: str
    content: str
    read_at: datetime
    tokens: int
    relevance_score: float = 1.0
    access_count: int = 1

    @classmethod
    def from_file(cls, path: str, content: str) -> "FileCache":
        return cls(
            path=path,
            content=content,
            read_at=datetime.utcnow(),
            tokens=estimate_tokens(content)
        )


@dataclass
class ActionRecord:
    """Record of an action taken"""
    tool_name: str
    args: Dict[str, Any]
    result: str
    success: bool
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def signature(self) -> str:
        """Unique signature for deduplication"""
        return f"{self.tool_name}:{json.dumps(self.args, sort_keys=True)}"


@dataclass
class Finding:
    """A key discovery or insight"""
    content: str
    source: str  # Which tool/file produced this
    importance: float = 1.0  # 0-1 scale
    timestamp: datetime = field(default_factory=datetime.utcnow)


# =============================================================================
# SMART MEMORY SYSTEM
# =============================================================================

class SmartMemory:
    """
    Intelligent memory system that fully utilizes context window.

    Features:
    - Active retrieval before every LLM call
    - File caching with deduplication
    - Relevance-based context selection
    - Loop detection
    - Cross-session learning
    """

    def __init__(self, db_path: str = ".fde_memory"):
        self.db_path = db_path
        self.db = lancedb.connect(db_path)
        self._embedding_model = None

        # Current session state
        self.mission: str = ""
        self.mission_embedding: Optional[List[float]] = None

        # File cache - full contents of read files
        self.file_cache: Dict[str, FileCache] = {}

        # Action history - what we've done this session
        self.actions: List[ActionRecord] = []
        self.action_signatures: Set[str] = set()  # For loop detection

        # Findings - key discoveries
        self.findings: List[Finding] = []

        # Error tracking - failed attempts
        self.errors: List[ActionRecord] = []

        # Initialize vector store
        self._init_tables()

    @property
    def embedding_model(self):
        """Lazy load embedding model"""
        if self._embedding_model is None:
            self._embedding_model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
        return self._embedding_model

    def _embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings"""
        embeddings = list(self.embedding_model.embed(texts))
        return [e.tolist() for e in embeddings]

    def _init_tables(self):
        """Initialize LanceDB tables"""
        existing = self.db.table_names()

        if "code_index" not in existing:
            self.db.create_table("code_index", data=[{
                "id": "init",
                "path": "",
                "content": "",
                "chunk_type": "init",
                "vector": [0.0] * 384,
                "metadata": "{}"
            }], mode="overwrite")

        if "sessions" not in existing:
            self.db.create_table("sessions", data=[{
                "id": "init",
                "timestamp": datetime.utcnow().isoformat(),
                "mission": "",
                "summary": "",
                "vector": [0.0] * 384,
                "learnings": "[]",
                "success": False
            }], mode="overwrite")

    # =========================================================================
    # MISSION LIFECYCLE
    # =========================================================================

    def start_mission(self, mission: str):
        """Initialize memory for a new mission"""
        self.mission = mission
        self.mission_embedding = self._embed([mission])[0]

        # Clear session state
        self.file_cache = {}
        self.actions = []
        self.action_signatures = set()
        self.findings = []
        self.errors = []

        print(f"[Memory] Started mission, context budget: {AVAILABLE_CONTEXT:,} tokens")

    def end_mission(self, success: bool = True, summary: str = ""):
        """Save mission to long-term memory"""
        if not self.mission:
            return

        # Extract learnings
        learnings = self._extract_learnings()

        # Save to sessions table
        table = self.db.open_table("sessions")
        session_text = f"{self.mission}\n{summary}\n{' '.join(learnings)}"

        table.add([{
            "id": hashlib.md5(f"{self.mission}_{datetime.utcnow().isoformat()}".encode()).hexdigest()[:16],
            "timestamp": datetime.utcnow().isoformat(),
            "mission": self.mission,
            "summary": summary[:2000],
            "vector": self._embed([session_text])[0],
            "learnings": json.dumps(learnings),
            "success": success
        }])

        print(f"[Memory] Saved session with {len(learnings)} learnings")

    def _extract_learnings(self) -> List[str]:
        """Extract learnings from this session"""
        learnings = []

        # What tools were most useful
        tool_counts = defaultdict(int)
        for action in self.actions:
            if action.success:
                tool_counts[action.tool_name] += 1

        if tool_counts:
            top_tools = sorted(tool_counts.items(), key=lambda x: -x[1])[:3]
            learnings.append(f"Useful tools: {', '.join(t[0] for t in top_tools)}")

        # What files were important
        if self.file_cache:
            important_files = sorted(
                self.file_cache.values(),
                key=lambda f: f.access_count,
                reverse=True
            )[:5]
            learnings.append(f"Key files: {', '.join(f.path for f in important_files)}")

        # Key findings
        for finding in self.findings[:5]:
            learnings.append(f"Finding: {finding.content[:100]}")

        # Error patterns to avoid
        error_tools = set(e.tool_name for e in self.errors)
        if error_tools:
            learnings.append(f"Had errors with: {', '.join(error_tools)}")

        return learnings

    # =========================================================================
    # FILE CACHE OPERATIONS
    # =========================================================================

    def has_file(self, path: str) -> bool:
        """Check if file is already in cache"""
        return path in self.file_cache

    def get_cached_file(self, path: str) -> Optional[str]:
        """Get file from cache, updating access count"""
        if path in self.file_cache:
            self.file_cache[path].access_count += 1
            return self.file_cache[path].content
        return None

    def cache_file(self, path: str, content: str):
        """Add file to cache"""
        self.file_cache[path] = FileCache.from_file(path, content)

        # Also index for semantic search if not already indexed
        self._index_file_if_needed(path, content)

    def _index_file_if_needed(self, path: str, content: str):
        """Index file content for semantic search"""
        table = self.db.open_table("code_index")

        # Check if already indexed (by path)
        # For simplicity, we'll just add it (LanceDB handles updates)
        chunks = self._chunk_content(content, path)

        records = []
        for i, chunk in enumerate(chunks[:10]):  # Max 10 chunks per file
            chunk_id = hashlib.md5(f"{path}_{i}".encode()).hexdigest()[:16]
            records.append({
                "id": chunk_id,
                "path": path,
                "content": chunk[:2000],
                "chunk_type": "file",
                "vector": self._embed([chunk])[0],
                "metadata": json.dumps({"chunk_index": i})
            })

        if records:
            table.add(records)

    def _chunk_content(self, content: str, path: str) -> List[str]:
        """Split content into chunks for indexing"""
        max_chunk = 1000

        # Python: split by functions/classes
        if path.endswith(".py"):
            pattern = r'((?:def |class |async def )[^\n]+(?:\n(?:    [^\n]*)?)*)'
            matches = re.findall(pattern, content)
            if matches:
                return [m[:max_chunk] for m in matches if len(m.strip()) > 50]

        # Default: split by paragraphs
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

        return chunks if chunks else [content[:max_chunk]]

    # =========================================================================
    # ACTION TRACKING
    # =========================================================================

    def record_action(self, tool_name: str, args: Dict[str, Any], result: str, success: bool = True):
        """Record a tool action"""
        action = ActionRecord(
            tool_name=tool_name,
            args=args,
            result=result[:2000],  # Truncate for storage
            success=success
        )

        self.actions.append(action)
        self.action_signatures.add(action.signature())

        if not success:
            self.errors.append(action)

        # Auto-extract findings from successful reads
        if success and tool_name == "read_file" and "path" in args:
            self._auto_extract_findings(args["path"], result)

    def is_repeated_action(self, tool_name: str, args: Dict[str, Any]) -> bool:
        """Check if this exact action was already tried"""
        sig = f"{tool_name}:{json.dumps(args, sort_keys=True)}"
        return sig in self.action_signatures

    def get_similar_past_errors(self, tool_name: str) -> List[ActionRecord]:
        """Get past errors with similar tools"""
        return [e for e in self.errors if e.tool_name == tool_name]

    def _auto_extract_findings(self, path: str, content: str):
        """Auto-extract findings from file content"""
        # Look for TODOs, FIXMEs, important comments
        patterns = [
            (r'TODO[:\s](.+?)(?:\n|$)', "TODO"),
            (r'FIXME[:\s](.+?)(?:\n|$)', "FIXME"),
            (r'BUG[:\s](.+?)(?:\n|$)', "BUG"),
            (r'HACK[:\s](.+?)(?:\n|$)', "HACK"),
        ]

        for pattern, label in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches[:3]:  # Max 3 per type
                self.add_finding(f"{label}: {match.strip()}", source=path, importance=0.7)

    def add_finding(self, content: str, source: str, importance: float = 1.0):
        """Add a key finding"""
        self.findings.append(Finding(
            content=content,
            source=source,
            importance=importance
        ))

    # =========================================================================
    # CONTEXT BUILDING - THE KEY FUNCTION
    # =========================================================================

    def build_context_for_llm(self, current_step: str = "") -> str:
        """
        Build optimized context for the LLM using full context window.

        This is the main function that intelligently fills the context.
        """
        context_parts = []
        tokens_used = 0

        # 1. MISSION (always included)
        mission_section = f"=== MISSION ===\n{self.mission}\n"
        context_parts.append(mission_section)
        tokens_used += estimate_tokens(mission_section)

        # 2. PAST RELEVANT SESSIONS
        past_context = self._get_relevant_past_sessions(
            budget=CONTEXT_ALLOCATION["past_sessions"]
        )
        if past_context:
            context_parts.append(f"\n=== RELEVANT PAST EXPERIENCE ===\n{past_context}\n")
            tokens_used += estimate_tokens(past_context)

        # 3. RELEVANT CODEBASE CONTEXT (semantic search)
        query = current_step if current_step else self.mission
        code_context = self._get_relevant_code(
            query=query,
            budget=CONTEXT_ALLOCATION["codebase_context"]
        )
        if code_context:
            context_parts.append(f"\n=== RELEVANT CODE ===\n{code_context}\n")
            tokens_used += estimate_tokens(code_context)

        # 4. CACHED FILES (most recently/frequently accessed)
        files_context = self._get_cached_files_context(
            budget=CONTEXT_ALLOCATION["file_cache"]
        )
        if files_context:
            context_parts.append(f"\n=== FILES IN MEMORY ===\n{files_context}\n")
            tokens_used += estimate_tokens(files_context)

        # 5. WORKING MEMORY (recent actions)
        working_context = self._get_working_memory_context(
            budget=CONTEXT_ALLOCATION["working_memory"]
        )
        if working_context:
            context_parts.append(f"\n=== RECENT ACTIONS ===\n{working_context}\n")
            tokens_used += estimate_tokens(working_context)

        # 6. FINDINGS
        findings_context = self._get_findings_context(
            budget=CONTEXT_ALLOCATION["findings"]
        )
        if findings_context:
            context_parts.append(f"\n=== KEY FINDINGS ===\n{findings_context}\n")
            tokens_used += estimate_tokens(findings_context)

        # 7. ERROR HISTORY (to avoid repeating mistakes)
        error_context = self._get_error_context(
            budget=CONTEXT_ALLOCATION["error_history"]
        )
        if error_context:
            context_parts.append(f"\n=== ERRORS TO AVOID ===\n{error_context}\n")
            tokens_used += estimate_tokens(error_context)

        full_context = "".join(context_parts)

        print(f"[Memory] Built context: {tokens_used:,} tokens ({tokens_used*100//AVAILABLE_CONTEXT}% of budget)")

        return full_context

    def _get_relevant_past_sessions(self, budget: int) -> str:
        """Get relevant past session summaries"""
        if not self.mission_embedding:
            return ""

        try:
            table = self.db.open_table("sessions")
            results = table.search(self.mission_embedding).limit(5).to_list()

            parts = []
            tokens = 0

            for r in results:
                if r.get("id") == "init":
                    continue

                session_text = f"Mission: {r.get('mission', '')[:200]}\n"
                session_text += f"Outcome: {'Success' if r.get('success') else 'Failed'}\n"

                learnings = json.loads(r.get("learnings", "[]"))
                if learnings:
                    session_text += f"Learnings: {'; '.join(learnings[:3])}\n"

                session_tokens = estimate_tokens(session_text)
                if tokens + session_tokens > budget:
                    break

                parts.append(session_text)
                tokens += session_tokens

            return "\n".join(parts)
        except Exception as e:
            return ""

    def _get_relevant_code(self, query: str, budget: int) -> str:
        """Get relevant code snippets from index"""
        try:
            table = self.db.open_table("code_index")
            query_embedding = self._embed([query])[0]
            results = table.search(query_embedding).limit(20).to_list()

            parts = []
            tokens = 0
            seen_paths = set()

            for r in results:
                if r.get("id") == "init":
                    continue

                path = r.get("path", "")
                content = r.get("content", "")

                # Skip if we already have this file in cache (will be shown there)
                if path in self.file_cache:
                    continue

                # Skip duplicate paths
                if path in seen_paths:
                    continue
                seen_paths.add(path)

                snippet = f"--- {path} ---\n{content}\n"
                snippet_tokens = estimate_tokens(snippet)

                if tokens + snippet_tokens > budget:
                    break

                parts.append(snippet)
                tokens += snippet_tokens

            return "\n".join(parts)
        except Exception as e:
            return ""

    def _get_cached_files_context(self, budget: int) -> str:
        """Get cached file contents, prioritized by access frequency"""
        if not self.file_cache:
            return ""

        # Sort by access count (most accessed first)
        sorted_files = sorted(
            self.file_cache.values(),
            key=lambda f: (f.access_count, f.read_at),
            reverse=True
        )

        parts = []
        tokens = 0

        for fc in sorted_files:
            file_section = f"--- {fc.path} (accessed {fc.access_count}x) ---\n{fc.content}\n"
            file_tokens = estimate_tokens(file_section)

            if tokens + file_tokens > budget:
                # Try to fit truncated version
                remaining = budget - tokens
                if remaining > 500:
                    truncated = truncate_to_tokens(fc.content, remaining - 100)
                    parts.append(f"--- {fc.path} (truncated) ---\n{truncated}\n")
                break

            parts.append(file_section)
            tokens += file_tokens

        return "\n".join(parts)

    def _get_working_memory_context(self, budget: int) -> str:
        """Get recent action history"""
        if not self.actions:
            return ""

        parts = []
        tokens = 0

        # Show most recent actions first
        for action in reversed(self.actions[-20:]):  # Last 20 actions
            status = "✓" if action.success else "✗"
            action_text = f"{status} {action.tool_name}({json.dumps(action.args)[:100]})\n"
            action_text += f"   Result: {action.result[:200]}...\n"

            action_tokens = estimate_tokens(action_text)
            if tokens + action_tokens > budget:
                break

            parts.append(action_text)
            tokens += action_tokens

        return "\n".join(reversed(parts))  # Chronological order

    def _get_findings_context(self, budget: int) -> str:
        """Get key findings"""
        if not self.findings:
            return ""

        # Sort by importance
        sorted_findings = sorted(self.findings, key=lambda f: -f.importance)

        parts = []
        tokens = 0

        for finding in sorted_findings:
            finding_text = f"• [{finding.source}] {finding.content}\n"
            finding_tokens = estimate_tokens(finding_text)

            if tokens + finding_tokens > budget:
                break

            parts.append(finding_text)
            tokens += finding_tokens

        return "".join(parts)

    def _get_error_context(self, budget: int) -> str:
        """Get error history to avoid repeating"""
        if not self.errors:
            return ""

        parts = []
        tokens = 0

        for error in self.errors[-10:]:  # Last 10 errors
            error_text = f"FAILED: {error.tool_name}({json.dumps(error.args)[:50]})\n"
            error_text += f"  Reason: {error.result[:100]}\n"

            error_tokens = estimate_tokens(error_text)
            if tokens + error_tokens > budget:
                break

            parts.append(error_text)
            tokens += error_tokens

        return "".join(parts)

    # =========================================================================
    # UTILITY METHODS
    # =========================================================================

    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics"""
        return {
            "cached_files": len(self.file_cache),
            "cached_tokens": sum(f.tokens for f in self.file_cache.values()),
            "actions": len(self.actions),
            "findings": len(self.findings),
            "errors": len(self.errors),
            "context_budget": AVAILABLE_CONTEXT,
        }

    def index_directory(self, directory: str, extensions: List[str] = None) -> int:
        """Index a directory for semantic search"""
        if extensions is None:
            extensions = [".py", ".js", ".ts", ".md", ".txt", ".json", ".yaml", ".yml"]

        path = Path(directory)
        indexed = 0

        for ext in extensions:
            for file_path in path.rglob(f"*{ext}"):
                try:
                    # Skip very large files
                    if file_path.stat().st_size > 100000:  # 100KB
                        continue

                    content = file_path.read_text(errors='ignore')
                    if len(content) > 100:
                        self._index_file_if_needed(str(file_path), content)
                        indexed += 1
                except Exception:
                    continue

        return indexed
