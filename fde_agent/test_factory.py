import os
import sys
from dotenv import load_dotenv

# Add project root
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))

from src.tools.factory import spawn_new_tool
from src.core.dependencies import deps

def test_tool_spawning():
    print("--- Tool Factory Test ---")
    
    # 1. Define a dummy tool the agent "wrote"
    tool_name = "test_hello_tool"
    tool_code = """
@mcp.tool()
def hello_world(name: str):
    return f"Hello, {name}!"
"""
    print(f"Agent attempting to spawn tool: {tool_name}...")
    
    # 2. Call the tool function directly (simulating the LLM calling it)
    result = spawn_new_tool.invoke({
        "name": tool_name,
        "description": "A test tool that says hello.",
        "python_code": tool_code
    })
    
    print(f"Result: {result}")
    
    # 3. Verify in Database
    if deps.pg_conn:
        print("Verifying persistence in Supabase...")
        with deps.pg_conn.cursor() as cur:
            cur.execute("SELECT name, description FROM mcp_servers WHERE name = %s", (tool_name,))
            row = cur.fetchone()
            if row:
                print(f"SUCCESS: Found tool in DB: {row}")
            else:
                print("FAIL: Tool not found in DB.")
    else:
        print("SKIP: DB not connected, cannot verify persistence.")

if __name__ == "__main__":
    load_dotenv()
    test_tool_spawning()
