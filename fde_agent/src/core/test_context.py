"""
Test context management improvements
"""

import sys
sys.path.insert(0, "/Users/yeabsirateshome/Gimil/fde_agent")

from src.core.memory import (
    TokenCounter, estimate_tokens, truncate_to_tokens,
    HierarchicalMemory, ContextCompressor, MemoryItem
)
from src.core.context_manager import FDEContextManager, create_context_manager


def test_token_counter():
    """Test accurate token counting"""
    counter = TokenCounter()

    # Test basic counting
    text = "Hello, world!"
    tokens = counter.count(text)
    print(f"Token count for '{text}': {tokens}")

    # Test longer text
    long_text = "This is a longer piece of text that should have more tokens. " * 10
    tokens = counter.count(long_text)
    print(f"Token count for long text ({len(long_text)} chars): {tokens}")

    # Verify estimate_tokens function
    tokens2 = estimate_tokens(long_text)
    print(f"estimate_tokens(): {tokens2}")

    return True


def test_truncation():
    """Test smart truncation"""
    long_text = "Line " + "x" * 100 + "\n" * 50

    # Truncate to 20 tokens
    truncated = truncate_to_tokens(long_text, 20)
    print(f"Original length: {len(long_text)}")
    print(f"Truncated length: {len(truncated)}")
    print(f"Truncated tokens: {estimate_tokens(truncated)}")

    assert estimate_tokens(truncated) <= 25  # Allow some slack
    return True


def test_context_compressor():
    """Test smart compression"""
    compressor = ContextCompressor(max_context_tokens=100000)

    # Test file read compression
    file_content = "import os\nimport sys\n\n" + "def func():\n    pass\n" * 100
    compressed = compressor.compress_tool_result("read_file", file_content)
    print(f"File content: {len(file_content)} -> {len(compressed)} chars")
    assert len(compressed) < len(file_content)

    # Test summary creation
    items = [
        MemoryItem(content="read_file({path: test.py})", item_type="tool_call", metadata={"tool_name": "read_file"}),
        MemoryItem(content="def hello():\n    print('hi')", item_type="tool_result", metadata={"tool_name": "read_file"}),
        MemoryItem(content="write_file({path: out.py})", item_type="tool_call", metadata={"tool_name": "write_file"}),
        MemoryItem(content="File created successfully", item_type="tool_result", metadata={"tool_name": "write_file"}),
    ]

    summary = compressor.create_summary(items)
    print(f"Summary: {summary}")
    assert len(summary) < 200
    return True


def test_hierarchical_memory():
    """Test hierarchical memory with compression"""
    memory = HierarchicalMemory(
        working_budget=1000,  # Small budget to trigger compression
        session_budget=500,
        db_path=".test_memory"
    )

    # Start mission
    memory.start_mission("Test mission: create a Python app")

    # Add some tool calls and results
    for i in range(10):
        memory.add_tool_call("read_file", {"path": f"file{i}.py"})
        memory.add_tool_result("read_file", "def test():\n    pass\n" * 20)

    # Check stats
    stats = memory.get_stats()
    print(f"Memory stats: {stats}")

    # Get context - should be within budget
    context = memory.get_context_for_llm()
    context_tokens = estimate_tokens(context)
    print(f"Context tokens: {context_tokens}")
    print(f"Context preview: {context[:500]}...")

    # Verify memory is within budget (compression worked)
    assert stats["working_tokens"] <= 1000, "Should be within working budget"
    assert context_tokens < 1000, "Context should be compressed"
    return True


def test_fde_context_manager():
    """Test the new FDE context manager"""
    cm = create_context_manager(max_tokens=50000)

    cm.set_system_prompt("You are a coding agent. Be concise.")
    cm.set_task("Create a Python web scraper")

    # Simulate file reading
    cm.add_tool_result("read_file", {"path": "scraper.py"}, "import requests\n" * 50)

    # Simulate more interactions
    cm.add_assistant_response("I'll create the scraper.\nAction: write_file\nAction Input: {}")
    cm.add_tool_result("write_file", {"path": "scraper.py"}, "File written successfully")

    # Get messages
    messages = cm.get_messages_for_llm()
    print(f"Messages for LLM: {len(messages)} messages")

    # Check stats
    stats = cm.get_stats()
    print(f"Context manager stats: {stats}")

    # Find relevant files
    relevant = cm.get_relevant_files("web scraper requests")
    print(f"Relevant files: {relevant}")

    return True


def run_all_tests():
    """Run all tests"""
    tests = [
        ("Token Counter", test_token_counter),
        ("Truncation", test_truncation),
        ("Context Compressor", test_context_compressor),
        ("Hierarchical Memory", test_hierarchical_memory),
        ("FDE Context Manager", test_fde_context_manager),
    ]

    results = []
    for name, test_fn in tests:
        print(f"\n{'='*50}")
        print(f"Running: {name}")
        print('='*50)
        try:
            passed = test_fn()
            results.append((name, "PASS" if passed else "FAIL"))
            print(f"✓ {name} PASSED")
        except Exception as e:
            results.append((name, f"ERROR: {e}"))
            print(f"✗ {name} FAILED: {e}")

    print(f"\n{'='*50}")
    print("RESULTS:")
    print('='*50)
    for name, status in results:
        emoji = "✓" if status == "PASS" else "✗"
        print(f"{emoji} {name}: {status}")

    passed = sum(1 for _, s in results if s == "PASS")
    print(f"\nTotal: {passed}/{len(results)} passed")


if __name__ == "__main__":
    run_all_tests()
