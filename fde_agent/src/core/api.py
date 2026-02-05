from fastapi import FastAPI, BackgroundTasks, HTTPException, Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
import asyncio
import secrets
import sentry_sdk

from .agent import FDEAgent
from .dependencies import deps
from .config import settings

# Security Scheme
security = HTTPBearer()

async def verify_api_key(credentials: HTTPAuthorizationCredentials = Security(security)):
    if credentials.credentials != settings.FDE_MASTER_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return credentials.credentials

app = FastAPI(
    title="Gimil FDE Agent API", 
    description="Autonomous Forward Deployed Engineer Backend",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Sentry if configured
if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        send_default_pii=True,
        enable_logs=True,
        traces_sample_rate=1.0,
        profile_session_sample_rate=1.0,
        profile_lifecycle="trace",
    )

# =============================================================================
# In-Memory Storage (Replace with database in production)
# =============================================================================
missions: Dict[str, dict] = {}
agents_db: Dict[str, dict] = {
    "ag-01": {"id": "ag-01", "name": "Frontend Arch", "role": "UI/UX Specialist", "status": "active", "model": "claude-3.5-sonnet", "memory": "16GB", "created_at": "2024-10-15T10:00:00Z"},
    "ag-02": {"id": "ag-02", "name": "Backend Ops", "role": "Infrastructure", "status": "busy", "model": "claude-3.5-sonnet", "memory": "32GB", "created_at": "2024-10-16T14:30:00Z"},
    "ag-03": {"id": "ag-03", "name": "Security Sentinel", "role": "Security", "status": "active", "model": "claude-3-opus", "memory": "16GB", "created_at": "2024-11-01T09:00:00Z"},
}
api_keys_db: Dict[str, dict] = {
    "key-1": {"id": "key-1", "name": "Production Key", "prefix": "pk_live_", "created_at": "2024-10-24T00:00:00Z", "last_used": datetime.now().isoformat()},
    "key-2": {"id": "key-2", "name": "Test Environment", "prefix": "sk_test_", "created_at": "2024-11-02T00:00:00Z", "last_used": None},
}
agent_logs: Dict[str, List[dict]] = {}

# =============================================================================
# Pydantic Models
# =============================================================================

class MissionRequest(BaseModel):
    objective: str
    target_repo: Optional[str] = None

class MissionResponse(BaseModel):
    mission_id: str
    status: str

class AgentCreate(BaseModel):
    name: str
    role: str
    model: str = "claude-3.5-sonnet"
    memory: str = "16GB"

class AgentResponse(BaseModel):
    id: str
    name: str
    role: str
    status: str
    model: str
    memory: str
    created_at: str

class ApiKeyCreate(BaseModel):
    name: str

class ApiKeyResponse(BaseModel):
    id: str
    name: str
    prefix: str
    created_at: str
    last_used: Optional[str] = None

class ApiKeyCreatedResponse(BaseModel):
    id: str
    name: str
    key: str  # Full key shown only once

class SettingsUpdate(BaseModel):
    notifications_enabled: Optional[bool] = None
    default_model: Optional[str] = None
    log_retention_days: Optional[int] = None

class AnalyticsOverview(BaseModel):
    active_agents: int
    tasks_completed: int
    credits_remaining: float
    efficiency_score: float

# =============================================================================
# Mission Endpoints
# =============================================================================

@app.post("/mission", response_model=MissionResponse, dependencies=[Depends(verify_api_key)])
async def start_mission(request: MissionRequest, background_tasks: BackgroundTasks):
    mission_id = str(uuid.uuid4())
    missions[mission_id] = {
        "mission_id": mission_id,
        "status": "pending",
        "objective": request.objective,
        "logs": [],
        "created_at": datetime.now().isoformat()
    }
    
    background_tasks.add_task(run_agent_task, mission_id, request.objective)
    
    return {"mission_id": mission_id, "status": "started"}

@app.get("/mission/{mission_id}")
async def get_mission_status(mission_id: str):
    if mission_id not in missions:
        raise HTTPException(status_code=404, detail="Mission not found")
    return missions[mission_id]

async def run_agent_task(mission_id: str, objective: str):
    sentry_sdk.set_tag("mission_id", mission_id)
    sentry_sdk.add_breadcrumb(
        category="mission",
        message=f"Starting mission: {objective}",
        level="info"
    )

    missions[mission_id]["status"] = "running"
    try:
        agent = FDEAgent()
        result = agent.run(objective)
        
        missions[mission_id]["status"] = "completed"
        missions[mission_id]["result"] = result
        missions[mission_id]["logs"] = result.get("logs", [])
            
    except Exception as e:
        missions[mission_id]["status"] = "failed"
        missions[mission_id]["error"] = str(e)

# =============================================================================
# Agent Endpoints
# =============================================================================

@app.get("/agents", response_model=List[AgentResponse])
async def list_agents():
    return list(agents_db.values())

@app.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: str):
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agents_db[agent_id]

@app.post("/agents", response_model=AgentResponse, dependencies=[Depends(verify_api_key)])
async def create_agent(agent: AgentCreate):
    agent_id = f"ag-{str(uuid.uuid4())[:8]}"
    new_agent = {
        "id": agent_id,
        "name": agent.name,
        "role": agent.role,
        "status": "active",
        "model": agent.model,
        "memory": agent.memory,
        "created_at": datetime.now().isoformat()
    }
    agents_db[agent_id] = new_agent
    agent_logs[agent_id] = []
    return new_agent

@app.delete("/agents/{agent_id}", dependencies=[Depends(verify_api_key)])
async def delete_agent(agent_id: str):
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail="Agent not found")
    del agents_db[agent_id]
    if agent_id in agent_logs:
        del agent_logs[agent_id]
    return {"message": "Agent deleted"}

@app.get("/agents/{agent_id}/logs/stream")
async def stream_agent_logs(agent_id: str):
    """SSE endpoint for streaming agent logs in real-time."""
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    async def event_generator():
        last_index = 0
        while True:
            logs = agent_logs.get(agent_id, [])
            if len(logs) > last_index:
                for log in logs[last_index:]:
                    yield f"data: {log}\n\n"
                last_index = len(logs)
            await asyncio.sleep(1)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )

# =============================================================================
# API Key Endpoints
# =============================================================================

@app.get("/api-keys", response_model=List[ApiKeyResponse])
async def list_api_keys():
    return list(api_keys_db.values())

@app.post("/api-keys", response_model=ApiKeyCreatedResponse, dependencies=[Depends(verify_api_key)])
async def create_api_key(request: ApiKeyCreate):
    key_id = f"key-{str(uuid.uuid4())[:8]}"
    secret_part = secrets.token_urlsafe(24)
    full_key = f"sk_live_{secret_part}"
    
    api_keys_db[key_id] = {
        "id": key_id,
        "name": request.name,
        "prefix": "sk_live_",
        "created_at": datetime.now().isoformat(),
        "last_used": None
    }
    
    # Return full key only once
    return {"id": key_id, "name": request.name, "key": full_key}

@app.delete("/api-keys/{key_id}", dependencies=[Depends(verify_api_key)])
async def revoke_api_key(key_id: str):
    if key_id not in api_keys_db:
        raise HTTPException(status_code=404, detail="API key not found")
    del api_keys_db[key_id]
    return {"message": "API key revoked"}

# =============================================================================
# Settings Endpoints
# =============================================================================

app_settings = {
    "notifications_enabled": True,
    "default_model": "claude-3.5-sonnet",
    "log_retention_days": 30
}

@app.get("/settings")
async def get_settings():
    return app_settings

@app.patch("/settings", dependencies=[Depends(verify_api_key)])
async def update_settings(updates: SettingsUpdate):
    for key, value in updates.model_dump(exclude_unset=True).items():
        if value is not None:
            app_settings[key] = value
    return app_settings

# =============================================================================
# Analytics Endpoints
# =============================================================================

@app.get("/analytics/overview", response_model=AnalyticsOverview)
async def get_analytics_overview():
    return {
        "active_agents": len([a for a in agents_db.values() if a["status"] == "active"]),
        "tasks_completed": 1284,  # Mock data
        "credits_remaining": 420.50,
        "efficiency_score": 94.2
    }

@app.get("/analytics/usage")
async def get_usage_analytics(period: str = "7d"):
    # Mock usage data
    if period == "1d":
        points = 24
    elif period == "30d":
        points = 30
    else:  # 7d
        points = 7
    
    return [{"date": f"2024-01-{i+1:02d}", "tasks": 50 + (i * 10)} for i in range(points)]

# =============================================================================
# Health Endpoint
# =============================================================================

@app.get("/health")
def health():
    return {
        "status": "ok", 
        "version": "1.0.0",
        "components": {
            "supabase": "connected" if deps.pg_conn else "disconnected",
            "agents": len(agents_db)
        }
    }

@app.get("/sentry-debug")
async def trigger_error():
    division_by_zero = 1 / 0

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)

