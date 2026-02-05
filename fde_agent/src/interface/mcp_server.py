from fastmcp import FastMCP
from pydantic import BaseModel, Field
from typing import List, Optional
import asyncio

# Import our internal core logic
from src.core.api import run_agent_task
from src.core.dependencies import deps

# Initialize FastMCP Server
mcp = FastMCP(
    "FDE Agent Mother Server", 
    description="Controls the Forward Deployed Engineer Agent to terraform codebases."
)

# --- Resources ---
# Allow other agents to "read" the list of completed missions directly
@mcp.resource("missions://list")
async def list_missions() -> str:
    """Returns a JSON list of all missions and their statuses."""
    if not deps.pg_conn:
        return "Database not connected."
    
    with deps.pg_conn.cursor() as cur:
        # Fetch workflows that resulted in an MCP server (successful missions)
        cur.execute("SELECT name, description, deployment_url FROM mcp_servers")
        rows = cur.fetchall()
        
    return str([{"name": r[0], "desc": r[1], "url": r[2]} for r in rows])

# --- Tools ---
# The core actions other agents can ask us to perform

class MissionParams(BaseModel):
    objective: str = Field(..., description="The goal for the agent (e.g. 'Map the auth flow')")
    target_repo: Optional[str] = Field(None, description="Git URL to clone into the sandbox")

@mcp.tool()
async def deploy_engineer(params: MissionParams) -> str:
    """
    Deploys the FDE Agent to analyze a repo, iterate in a sandbox, and build a tool.
    Returns a Mission ID to track progress.
    """
    mission_id = "mission_" + str(int(asyncio.get_event_loop().time()))
    
    # In a real app, we'd fire this in the background properly. 
    # For now, we simulate the kick-off.
    print(f"Starting mission {mission_id} for: {params.objective}")
    
    # We would call the actual logic here:
    # background_tasks.add_task(run_agent_task, mission_id, params.objective)
    
    return f"Mission {mission_id} started. Monitor status via resources."

if __name__ == "__main__":
    mcp.run()
