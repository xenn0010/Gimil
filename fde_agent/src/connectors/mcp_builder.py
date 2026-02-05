from typing import Dict

class MCPBuilder:
    """
    The 'Terraformer' Engine.
    Takes a discovered manual workflow and wraps it into a FastMCP Server (API).
    """
    
    def generate_server_code(self, workflow: Dict) -> str:
        """
        Generates Python code for a FastMCP server that exposes the script as a tool.
        """
        script_path = workflow['script_path']
        tool_name = workflow['name'].lower().replace(" ", "_")
        
        # This code template creates a real MCP server
        code = f"""
from mcp.server.fastmcp import FastMCP
import subprocess
import os

# Initialize the MCP Server
mcp = FastMCP("Client_Ops_Adapter")

@mcp.tool()
def {tool_name}(environment: str = "PROD", force: bool = False):
    """
    {workflow['trigger_intent']}.
    Automatically discovered from human workflow.
    Executes: {script_path}
    """
    
    # Construct command based on discovered context
    cmd_parts = []
    
    # Set Environment Variables
    env_vars = os.environ.copy()
    if environment:
        env_vars["ENV"] = environment
        
    cmd_parts.append("{script_path}")
    
    if force:
        cmd_parts.append("--force")
        
    print(f"Executing: {{' '.join(cmd_parts)}}")
    
    try:
        result = subprocess.run(
            cmd_parts, 
            capture_output=True, 
            text=True, 
            env=env_vars,
            check=True
        )
        return f"Success: {{result.stdout}}"
    except subprocess.CalledProcessError as e:
        return f"Error: {{e.stderr}}"

if __name__ == "__main__":
    mcp.run()
"""
        return code
