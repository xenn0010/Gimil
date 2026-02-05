# FDE Agent API Documentation

REST API for integrating the Forward Deployed Engineer autonomous agent into any workflow.

## Base URL

```
http://localhost:8000
```

## Quick Start

```bash
# Start the API server
cd fde_agent
source venv/bin/activate
python -m uvicorn api:app --host 0.0.0.0 --port 8000

# Or use Docker
docker-compose up
```

---

## Endpoints

### Health Check

#### `GET /health`

Check API and CWM model status.

**Response:**
```json
{
  "status": "healthy",
  "cwm_url": "http://165.245.133.196:8080",
  "cwm_status": "healthy",
  "timestamp": "2024-01-15T10:30:00.000000"
}
```

---

### Synchronous Execution

#### `POST /run`

Run a mission and wait for the result. **Blocking** - the request won't return until the agent completes.

**Request Body:**
```json
{
  "mission": "List all Python files in /tmp and describe what you find",
  "timeout": 600,
  "metadata": {
    "user_id": "123",
    "project": "my-project"
  }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `mission` | string | Yes | The task for the agent to execute |
| `timeout` | integer | No | Max execution time in seconds (default: 600) |
| `metadata` | object | No | Custom metadata to include in response |

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "created_at": "2024-01-15T10:30:00.000000",
  "completed_at": "2024-01-15T10:30:45.000000",
  "mission": "List all Python files in /tmp...",
  "result": "Found 3 Python files:\n1. script.py - A data processing script...",
  "logs": ["🔧 Tool Call: list_directory(...)", "📋 Tool Result: ..."],
  "error": null,
  "duration_seconds": 45.2,
  "metadata": {"user_id": "123", "project": "my-project"}
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"mission": "Create a hello world Python script in /tmp"}'
```

---

### Asynchronous Execution

#### `POST /jobs`

Submit a mission for async execution. Returns immediately with a job ID.

**Request Body:**
```json
{
  "mission": "Review the code in /path/to/repo and identify bugs",
  "webhook_url": "https://your-app.com/webhook/fde-callback",
  "timeout": 600,
  "metadata": {"pr_number": 42}
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `mission` | string | Yes | The task for the agent to execute |
| `webhook_url` | string | No | URL to POST results when complete |
| `timeout` | integer | No | Max execution time in seconds (default: 600) |
| `metadata` | object | No | Custom metadata to include in response |

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "created_at": "2024-01-15T10:30:00.000000",
  "mission": "Review the code...",
  "metadata": {"pr_number": 42}
}
```

**Example:**
```bash
# Submit job
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"mission": "Find and fix TODOs in the codebase"}'

# Response: {"job_id": "abc123...", "status": "pending", ...}
```

---

#### `GET /jobs/{job_id}`

Get the status and result of an async job.

**Response (pending/running):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "created_at": "2024-01-15T10:30:00.000000",
  "completed_at": null,
  "mission": "Review the code...",
  "result": null,
  "logs": [],
  "error": null,
  "duration_seconds": null,
  "metadata": {}
}
```

**Response (completed):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "created_at": "2024-01-15T10:30:00.000000",
  "completed_at": "2024-01-15T10:32:15.000000",
  "mission": "Review the code...",
  "result": "Code review complete. Found 3 issues:\n1. ...",
  "logs": ["🔧 Tool Call: read_file(...)", "..."],
  "error": null,
  "duration_seconds": 135.4,
  "metadata": {}
}
```

**Example:**
```bash
curl http://localhost:8000/jobs/550e8400-e29b-41d4-a716-446655440000
```

---

#### `GET /jobs`

List all jobs, optionally filtered by status.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `status` | string | Filter by status: `pending`, `running`, `completed`, `failed`, `cancelled` |
| `limit` | integer | Max number of jobs to return (default: 50) |

**Response:**
```json
[
  {
    "job_id": "abc123",
    "status": "completed",
    "created_at": "2024-01-15T10:30:00.000000",
    "mission": "Fix the bug...",
    "metadata": {}
  },
  {
    "job_id": "def456",
    "status": "running",
    "created_at": "2024-01-15T10:35:00.000000",
    "mission": "Review PR #42...",
    "metadata": {}
  }
]
```

**Example:**
```bash
# List all jobs
curl http://localhost:8000/jobs

# List only completed jobs
curl "http://localhost:8000/jobs?status=completed&limit=10"
```

---

#### `DELETE /jobs/{job_id}`

Cancel a pending or running job.

**Response:**
```json
{
  "message": "Job cancelled",
  "job_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Example:**
```bash
curl -X DELETE http://localhost:8000/jobs/550e8400-e29b-41d4-a716-446655440000
```

---

### Streaming Execution

#### `POST /stream`

Stream mission execution via Server-Sent Events (SSE). Provides real-time updates.

**Request Body:**
```json
{
  "mission": "Create a Python web scraper"
}
```

**Response (SSE stream):**
```
data: {'event': 'start', 'mission': 'Create a Python web scraper'}

data: {'event': 'log', 'data': '🔧 Tool Call: write_file(...)'}

data: {'event': 'log', 'data': '📋 Tool Result: Wrote 45 lines...'}

data: {'event': 'complete', 'result': 'Created scraper.py with...'}

data: {'event': 'done'}
```

**Event Types:**
| Event | Description |
|-------|-------------|
| `start` | Mission started |
| `log` | Agent action/tool result |
| `complete` | Mission completed successfully |
| `error` | Mission failed with error |
| `done` | Stream ended |

**Example (JavaScript):**
```javascript
const eventSource = new EventSource('/stream', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({mission: 'Create a hello world script'})
});

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(data.event, data.data || data.result);
};
```

**Example (Python):**
```python
import httpx

with httpx.stream('POST', 'http://localhost:8000/stream',
                  json={'mission': 'List files'}) as response:
    for line in response.iter_lines():
        if line.startswith('data: '):
            print(line[6:])
```

---

### Mission Templates

#### `GET /templates`

List available predefined mission templates.

**Response:**
```json
{
  "fix-github-issue": {
    "description": "Find a \"good first issue\" on GitHub, fix it, and create a PR.",
    "template": "Find a \"good first issue\" on GitHub..."
  },
  "code-review": {
    "description": "Review the code in {repo_path} and provide feedback.",
    "template": "Review the code in {repo_path}..."
  },
  "refactor": {
    "description": "Refactor {file_path} to improve code quality.",
    "template": "..."
  },
  "add-tests": {
    "description": "Add unit tests for {file_path}.",
    "template": "..."
  }
}
```

---

#### `POST /templates/{template_name}`

Run a predefined template with parameters.

**Path Parameters:**
| Parameter | Description |
|-----------|-------------|
| `template_name` | Name of the template (e.g., `code-review`) |

**Query Parameters:**
| Parameter | Description |
|-----------|-------------|
| `params` | Template parameters as JSON object |
| `webhook_url` | Optional webhook URL |

**Example:**
```bash
# Run code review template
curl -X POST "http://localhost:8000/templates/code-review" \
  -H "Content-Type: application/json" \
  -d '{"repo_path": "/path/to/my/repo"}'

# Run add-tests template
curl -X POST "http://localhost:8000/templates/add-tests" \
  -H "Content-Type: application/json" \
  -d '{"file_path": "/path/to/myfile.py"}'
```

---

## Status Codes

| Code | Description |
|------|-------------|
| `200` | Success |
| `400` | Bad request (missing parameters, invalid input) |
| `404` | Resource not found (job ID, template name) |
| `500` | Internal server error |

---

## Webhooks

When you provide a `webhook_url`, the API will POST the full job result to that URL when the job completes:

```json
POST https://your-app.com/webhook/fde-callback

{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "created_at": "2024-01-15T10:30:00.000000",
  "completed_at": "2024-01-15T10:32:15.000000",
  "mission": "Fix the bug in auth.py",
  "result": "Fixed the authentication bug by...",
  "logs": [...],
  "error": null,
  "duration_seconds": 135.4,
  "metadata": {"pr_number": 42}
}
```

---

## SDK Usage

### Python SDK

```python
from fde_agent.sdk import FDEClient

# Connect to API
client = FDEClient("http://localhost:8000")

# Synchronous execution
result = client.run("Fix the bug in auth.py")
print(result.result)

# Async execution
job_id = client.submit("Review the codebase")
result = client.wait(job_id)

# Streaming
for event in client.stream("Create a REST API"):
    print(event)

# With webhook
job_id = client.submit(
    "Deploy to production",
    webhook_url="https://my-app.com/webhook"
)
```

### Embedded Agent

```python
from fde_agent.sdk import Agent

# Run locally (no API server needed)
agent = Agent()
result = agent.run("List all TODO comments in the codebase")
print(result.result)

# With streaming output
result = agent.run("Refactor the auth module", stream=True)
```

---

## Docker Deployment

```yaml
# docker-compose.yml
version: '3.8'
services:
  fde-agent:
    build: .
    ports:
      - "8000:8000"
    environment:
      - CWM_URL=http://your-cwm-server:8080
```

```bash
docker-compose up -d
```

---

## Rate Limits

The API does not currently enforce rate limits, but consider implementing them for production:

- Recommended: 10 requests/minute for `/run` and `/jobs`
- Streaming connections: 5 concurrent per client

---

## Error Handling

All errors return JSON with an `error` field:

```json
{
  "detail": "Job not found"
}
```

Common errors:
- `404`: Job or template not found
- `400`: Missing required parameters
- `500`: Agent execution failed

---

## OpenAPI/Swagger

Interactive API documentation is available at:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`
