from langchain_core.tools import tool
import ast
from src.core.dependencies import deps

@tool
def spawn_new_tool(name: str, description: str, python_code: str) -> str:
    """
    Registers a new capability (tool) for the agent or other agents to use.
    
    Args:
        name: The unique name of the tool (e.g., 'backup_database').
        description: What the tool does.
        python_code: The fully functional Python code for the tool. 
                     It MUST include imports and be a self-contained script or function.
                     Ideally, it should follow FastMCP patterns.
    
    Returns:
        A success message or an error description.
    """
    # 1. Basic Validation: Check for syntax errors
    try:
        ast.parse(python_code)
    except SyntaxError as e:
        return f"Failed to spawn tool '{name}': Syntax Error in code: {e}"

    # 2. Persist to Database (Memory)
    # We store it so it survives restarts and can be loaded by the MCP server
    saved_to = "Ephemerally"
    
    if deps.pg_conn:
        try:
            with deps.pg_conn.cursor() as cur:
                # Upsert logic (update if exists)
                cur.execute("""
                    INSERT INTO mcp_servers (name, description, server_code, tool_schema)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (name) 
                    DO UPDATE SET server_code = EXCLUDED.server_code, 
                                  description = EXCLUDED.description,
                                  created_at = now();
                """, (name, description, python_code, "{}")) 
            saved_to = "Database"
        except Exception as e:
            # Fallback to local file if DB fails
            _save_to_local_file(name, description, python_code)
            saved_to = "Local File (DB Error)"
    else:
        _save_to_local_file(name, description, python_code)
        saved_to = "Local File (No DB)"
        
    return f"Success: Tool '{name}' has been spawned. Persisted to: {saved_to}."

def _save_to_local_file(name, description, code):
    import json
    import os
    
    file_path = "generated_tools.json"
    data = {}
    
    if os.path.exists(file_path):
        try:
            with open(file_path, "r") as f:
                data = json.load(f)
        except:
            pass
            
    data[name] = {
        "description": description,
        "code": code
    }
    
    with open(file_path, "w") as f:
        json.dump(data, f, indent=2)
