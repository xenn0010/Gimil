"""
Workflow-to-API Engine
The core FDE capability: Turn any manual workflow into a callable API.

Usage:
    1. Describe a workflow in natural language
    2. Gimil creates an executable API endpoint
    3. Call the API whenever you need that workflow run
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import json
import asyncio

app = FastAPI(
    title="Gimil Workflow Engine",
    description="Turn any workflow into an API endpoint",
    version="1.0.0"
)

# ============================================================================
# Workflow Storage
# ============================================================================

# In production, this would be a database
workflows: Dict[str, dict] = {}
executions: Dict[str, dict] = {}

# ============================================================================
# Models
# ============================================================================

class WorkflowStep(BaseModel):
    """A single step in a workflow."""
    order: int
    description: str
    tool: str = Field(..., description="Tool to use: shell, http, file, gui, wait")
    params: Dict[str, Any] = Field(default_factory=dict)
    
class WorkflowCreate(BaseModel):
    """Create a new workflow from description."""
    name: str = Field(..., description="Workflow name (becomes the endpoint)")
    description: str = Field(..., description="What this workflow does")
    steps: List[WorkflowStep]
    schedule: Optional[str] = Field(None, description="Cron expression for scheduling")

class WorkflowFromNaturalLanguage(BaseModel):
    """Create workflow from plain English description."""
    name: str
    description: str = Field(..., description="""
        Describe the workflow in plain English. Example:
        "Every day at 9am, download the CSV from https://data.gov/export.csv,
        filter rows where status='active', save to our database, 
        then send a Slack message to #data-team with the count."
    """)

class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: str
    endpoint: str
    steps: List[WorkflowStep]
    created_at: str

class ExecutionResponse(BaseModel):
    execution_id: str
    workflow_id: str
    status: str
    started_at: str
    completed_at: Optional[str]
    result: Optional[Dict[str, Any]]
    logs: List[str]


# ============================================================================
# Workflow Parser (Natural Language → Steps)
# ============================================================================

def parse_natural_language_workflow(description: str) -> List[WorkflowStep]:
    """
    Parse a natural language workflow description into executable steps.
    In production, this would call an LLM. For demo, we use pattern matching.
    """
    steps = []
    order = 1
    
    # Common patterns
    description_lower = description.lower()
    
    # HTTP patterns
    if "download" in description_lower and "http" in description_lower:
        import re
        urls = re.findall(r'https?://[^\s,]+', description)
        for url in urls:
            steps.append(WorkflowStep(
                order=order,
                description=f"Download from {url}",
                tool="http",
                params={"method": "GET", "url": url}
            ))
            order += 1
    
    # File patterns
    if "save" in description_lower or "write" in description_lower:
        steps.append(WorkflowStep(
            order=order,
            description="Save data to file/database",
            tool="file",
            params={"action": "write", "path": "output.json"}
        ))
        order += 1
    
    # Filter/transform patterns
    if "filter" in description_lower:
        import re
        match = re.search(r"filter.*where\s+(\w+)\s*=\s*'?(\w+)'?", description_lower)
        if match:
            steps.append(WorkflowStep(
                order=order,
                description=f"Filter data where {match.group(1)}={match.group(2)}",
                tool="transform",
                params={"filter_field": match.group(1), "filter_value": match.group(2)}
            ))
            order += 1
    
    # Notification patterns
    if "slack" in description_lower or "email" in description_lower or "notify" in description_lower:
        steps.append(WorkflowStep(
            order=order,
            description="Send notification",
            tool="notify",
            params={"channel": "default"}
        ))
        order += 1
    
    # Shell command patterns
    if "run" in description_lower and ("command" in description_lower or "script" in description_lower):
        steps.append(WorkflowStep(
            order=order,
            description="Execute shell command",
            tool="shell",
            params={"command": "echo 'Placeholder command'"}
        ))
        order += 1
    
    # Wait patterns
    if "wait" in description_lower or "delay" in description_lower:
        import re
        match = re.search(r'(\d+)\s*(second|minute|hour)', description_lower)
        if match:
            seconds = int(match.group(1))
            unit = match.group(2)
            if "minute" in unit:
                seconds *= 60
            elif "hour" in unit:
                seconds *= 3600
            steps.append(WorkflowStep(
                order=order,
                description=f"Wait {match.group(1)} {unit}s",
                tool="wait",
                params={"seconds": seconds}
            ))
            order += 1
    
    # If no patterns matched, create a generic step
    if not steps:
        steps.append(WorkflowStep(
            order=1,
            description=description,
            tool="llm",
            params={"prompt": description}
        ))
    
    return steps


# ============================================================================
# Workflow Executor
# ============================================================================

async def execute_step(step: WorkflowStep, context: dict) -> dict:
    """Execute a single workflow step."""
    result = {"step": step.order, "status": "completed", "output": None}
    
    if step.tool == "http":
        import httpx
        async with httpx.AsyncClient() as client:
            method = step.params.get("method", "GET")
            url = step.params["url"]
            if method == "GET":
                resp = await client.get(url)
            else:
                resp = await client.post(url, json=step.params.get("body", {}))
            result["output"] = {"status_code": resp.status_code, "body": resp.text[:1000]}
            context["last_response"] = resp.text
    
    elif step.tool == "shell":
        import subprocess
        proc = subprocess.run(
            step.params["command"],
            shell=True,
            capture_output=True,
            text=True,
            timeout=60
        )
        result["output"] = {"stdout": proc.stdout, "stderr": proc.stderr, "code": proc.returncode}
    
    elif step.tool == "file":
        action = step.params.get("action", "write")
        path = step.params.get("path", "output.txt")
        if action == "write":
            with open(path, "w") as f:
                f.write(json.dumps(context.get("data", {}), indent=2))
            result["output"] = {"written_to": path}
        elif action == "read":
            with open(path, "r") as f:
                context["data"] = f.read()
            result["output"] = {"read_from": path}
    
    elif step.tool == "wait":
        seconds = step.params.get("seconds", 1)
        await asyncio.sleep(seconds)
        result["output"] = {"waited_seconds": seconds}
    
    elif step.tool == "notify":
        # Placeholder for Slack/email integration
        result["output"] = {"notification": "sent", "channel": step.params.get("channel")}
    
    elif step.tool == "transform":
        # Simple data transformation
        result["output"] = {"transformed": True, "filter": step.params}
    
    else:
        result["output"] = {"note": f"Unknown tool: {step.tool}"}
    
    return result


async def execute_workflow(workflow_id: str, execution_id: str):
    """Execute a complete workflow."""
    workflow = workflows[workflow_id]
    execution = executions[execution_id]
    
    context = {}
    execution["logs"].append(f"Starting workflow: {workflow['name']}")
    
    try:
        for step in workflow["steps"]:
            execution["logs"].append(f"Executing step {step['order']}: {step['description']}")
            step_obj = WorkflowStep(**step)
            result = await execute_step(step_obj, context)
            execution["logs"].append(f"Step {step['order']} completed: {json.dumps(result['output'])[:200]}")
            
        execution["status"] = "completed"
        execution["result"] = {"context": context, "steps_executed": len(workflow["steps"])}
    
    except Exception as e:
        execution["status"] = "failed"
        execution["logs"].append(f"Error: {str(e)}")
        execution["result"] = {"error": str(e)}
    
    finally:
        execution["completed_at"] = datetime.now().isoformat()


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/")
def root():
    return {
        "service": "Gimil Workflow Engine",
        "description": "Turn any workflow into an API",
        "endpoints": {
            "create_workflow": "POST /workflows",
            "create_from_description": "POST /workflows/natural",
            "list_workflows": "GET /workflows",
            "run_workflow": "POST /workflows/{name}/run",
            "get_execution": "GET /executions/{id}"
        }
    }


@app.post("/workflows", response_model=WorkflowResponse)
def create_workflow(workflow: WorkflowCreate):
    """Create a workflow with explicit steps."""
    workflow_id = str(uuid.uuid4())
    
    workflows[workflow_id] = {
        "id": workflow_id,
        "name": workflow.name,
        "description": workflow.description,
        "steps": [step.dict() for step in workflow.steps],
        "schedule": workflow.schedule,
        "created_at": datetime.now().isoformat()
    }
    
    return WorkflowResponse(
        id=workflow_id,
        name=workflow.name,
        description=workflow.description,
        endpoint=f"/workflows/{workflow.name}/run",
        steps=workflow.steps,
        created_at=workflows[workflow_id]["created_at"]
    )


@app.post("/workflows/natural", response_model=WorkflowResponse)
def create_workflow_from_description(request: WorkflowFromNaturalLanguage):
    """
    Create a workflow from natural language description.
    
    Example:
        "Every day, download sales data from our API, 
         filter for transactions over $10000, 
         save to the data warehouse, 
         and notify the finance team on Slack."
    """
    # Parse natural language into steps
    steps = parse_natural_language_workflow(request.description)
    
    workflow_id = str(uuid.uuid4())
    
    workflows[workflow_id] = {
        "id": workflow_id,
        "name": request.name,
        "description": request.description,
        "steps": [step.dict() for step in steps],
        "schedule": None,
        "created_at": datetime.now().isoformat()
    }
    
    return WorkflowResponse(
        id=workflow_id,
        name=request.name,
        description=request.description,
        endpoint=f"/workflows/{request.name}/run",
        steps=steps,
        created_at=workflows[workflow_id]["created_at"]
    )


@app.get("/workflows")
def list_workflows():
    """List all registered workflows."""
    return {
        "workflows": [
            {
                "id": w["id"],
                "name": w["name"],
                "description": w["description"][:100],
                "endpoint": f"/workflows/{w['name']}/run",
                "steps_count": len(w["steps"])
            }
            for w in workflows.values()
        ]
    }


@app.get("/workflows/{workflow_id}")
def get_workflow(workflow_id: str):
    """Get workflow details."""
    # Search by ID or name
    for wf in workflows.values():
        if wf["id"] == workflow_id or wf["name"] == workflow_id:
            return wf
    raise HTTPException(status_code=404, detail="Workflow not found")


@app.post("/workflows/{workflow_name}/run")
async def run_workflow(workflow_name: str, background_tasks: BackgroundTasks):
    """
    Execute a workflow.
    Returns immediately with execution ID; workflow runs in background.
    """
    # Find workflow by name
    workflow = None
    for wf in workflows.values():
        if wf["name"] == workflow_name:
            workflow = wf
            break
    
    if not workflow:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_name}' not found")
    
    execution_id = str(uuid.uuid4())
    
    executions[execution_id] = {
        "execution_id": execution_id,
        "workflow_id": workflow["id"],
        "workflow_name": workflow_name,
        "status": "running",
        "started_at": datetime.now().isoformat(),
        "completed_at": None,
        "result": None,
        "logs": []
    }
    
    # Run in background
    background_tasks.add_task(execute_workflow, workflow["id"], execution_id)
    
    return {
        "execution_id": execution_id,
        "status": "started",
        "check_status_at": f"/executions/{execution_id}"
    }


@app.get("/executions/{execution_id}", response_model=ExecutionResponse)
def get_execution(execution_id: str):
    """Get execution status and results."""
    if execution_id not in executions:
        raise HTTPException(status_code=404, detail="Execution not found")
    return executions[execution_id]


@app.get("/executions")
def list_executions():
    """List all workflow executions."""
    return {
        "executions": [
            {
                "execution_id": e["execution_id"],
                "workflow_name": e["workflow_name"],
                "status": e["status"],
                "started_at": e["started_at"]
            }
            for e in executions.values()
        ]
    }


# ============================================================================
# Pre-built Example Workflows
# ============================================================================

@app.on_event("startup")
async def load_examples():
    """Load example workflows on startup."""
    
    # Example 1: Health check workflow
    example1_id = str(uuid.uuid4())
    workflows[example1_id] = {
        "id": example1_id,
        "name": "health-check",
        "description": "Check if external services are responding",
        "steps": [
            {"order": 1, "description": "Check Google", "tool": "http", "params": {"method": "GET", "url": "https://google.com"}},
            {"order": 2, "description": "Wait 1 second", "tool": "wait", "params": {"seconds": 1}},
            {"order": 3, "description": "Check GitHub", "tool": "http", "params": {"method": "GET", "url": "https://api.github.com"}},
        ],
        "schedule": None,
        "created_at": datetime.now().isoformat()
    }
    
    # Example 2: System info
    example2_id = str(uuid.uuid4())
    workflows[example2_id] = {
        "id": example2_id,
        "name": "system-info",
        "description": "Get current system information",
        "steps": [
            {"order": 1, "description": "Get hostname", "tool": "shell", "params": {"command": "hostname"}},
            {"order": 2, "description": "Get disk usage", "tool": "shell", "params": {"command": "df -h"}},
            {"order": 3, "description": "Get memory", "tool": "shell", "params": {"command": "free -h || vm_stat"}},
        ],
        "schedule": None,
        "created_at": datetime.now().isoformat()
    }


# ============================================================================
# Run
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
