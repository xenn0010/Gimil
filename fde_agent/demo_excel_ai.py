"""
FDE Agent Demo: Computer Use + AI Delegation

This demo shows the agent:
1. Opening an Excel file on your computer
2. Taking a screenshot to see the data
3. Using vision to understand the spreadsheet
4. Delegating to another AI to analyze/process the data
5. Typing the results back

This demonstrates capabilities that cloud AI agents (Claude, ChatGPT) cannot do:
- Real computer control
- Seeing your actual screen
- Interacting with local files
- Chaining multiple AI systems
"""

import httpx
import base64
import json
import time
from src.core.llm import ChatCWM
from src.tools.computer_use import (
    take_screenshot, click_at, double_click_at,
    type_text, press_key, open_application, open_file,
    get_active_window, wait_seconds
)
from src.tools.vision_tools import describe_screen, parse_screenshot


def call_cwm(prompt: str, max_tokens: int = 500) -> str:
    """Call CWM directly for quick responses"""
    response = httpx.post(
        "http://165.245.133.196:8080/v1/chat/completions",
        json={
            "model": "facebook/cwm",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": 0
        },
        timeout=120.0
    )
    return response.json()["choices"][0]["message"]["content"]


def demo_excel_analysis(excel_path: str):
    """
    Demo: Open Excel, read with vision, analyze with AI
    """
    print("="*60)
    print("FDE AGENT DEMO: Excel Analysis with Computer Use")
    print("="*60)

    # Step 1: Open the Excel file
    print("\n[Step 1] Opening Excel file...")
    result = open_file.invoke({"file_path": excel_path})
    print(f"  → {result}")

    # Wait for Excel to load
    print("\n[Step 2] Waiting for Excel to load...")
    wait_seconds.invoke({"seconds": 3})

    # Check active window
    window = get_active_window.invoke({})
    print(f"  → Active window: {window}")

    # Step 3: Take screenshot
    print("\n[Step 3] Taking screenshot of Excel...")
    screenshot_b64 = take_screenshot.invoke({})

    if screenshot_b64.startswith("Error"):
        print(f"  → Error: {screenshot_b64}")
        return

    print(f"  → Screenshot captured ({len(screenshot_b64)} bytes)")

    # Save for debugging
    with open("/tmp/excel_screenshot.png", "wb") as f:
        f.write(base64.b64decode(screenshot_b64))
    print("  → Saved to /tmp/excel_screenshot.png")

    # Step 4: Use vision to understand the spreadsheet
    print("\n[Step 4] Analyzing spreadsheet with Vision AI...")

    # Call vision API to describe what's on screen
    try:
        vision_result = describe_screen.invoke({"image_base64": screenshot_b64})
        print(f"  → Vision analysis: {vision_result[:300]}...")
    except Exception as e:
        print(f"  → Vision API error: {e}")
        # Fallback: describe what we're trying to do
        vision_result = "Excel spreadsheet with data"

    # Step 5: Send to CWM for analysis
    print("\n[Step 5] Delegating to CWM for data analysis...")

    analysis_prompt = f"""You are analyzing an Excel spreadsheet.
Based on this description of what's visible:
{vision_result[:500]}

Please:
1. Identify what kind of data this appears to be
2. Suggest 3 useful analyses that could be done
3. Write a brief summary

Be concise."""

    print("  → Sending to CWM...")
    start = time.time()
    analysis = call_cwm(analysis_prompt, max_tokens=400)
    elapsed = time.time() - start

    print(f"  → CWM responded in {elapsed:.1f}s")
    print("\n" + "="*60)
    print("CWM ANALYSIS:")
    print("="*60)
    print(analysis)

    # Step 6: Type results somewhere (optional)
    print("\n[Step 6] Demo complete!")
    print("="*60)

    return {
        "screenshot": "/tmp/excel_screenshot.png",
        "vision_result": vision_result,
        "cwm_analysis": analysis
    }


def demo_full_workflow():
    """
    Full demo: Agent autonomously handles the task
    """
    print("="*60)
    print("FDE AGENT: Autonomous Computer Use Demo")
    print("="*60)

    from src.core.agent import FDEAgent

    # Create agent with all tools
    agent = FDEAgent(cwm_url="http://165.245.133.196:8080")
    print(f"\nAgent initialized with {len(agent.tools)} tools:")
    for tool in agent.tools:
        print(f"  - {tool.name}")

    # Give it a task
    task = """
    1. Take a screenshot of the current screen
    2. Use describe_screen to understand what's visible
    3. Tell me what applications are open and what you see
    """

    print(f"\nTask: {task}")
    print("\nRunning agent (streaming)...\n")

    result = agent.run_streaming(task)

    print("\n" + "="*60)
    print("RESULT:")
    print(result["final_answer"])


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # If Excel path provided, run Excel demo
        excel_path = sys.argv[1]
        demo_excel_analysis(excel_path)
    else:
        # Run basic screenshot demo
        print("Usage:")
        print("  python demo_excel_ai.py                    # Basic screenshot demo")
        print("  python demo_excel_ai.py /path/to/file.xlsx # Excel analysis demo")
        print()

        # Run basic demo
        demo_full_workflow()
