# FDE Agent: The AI Infrastructure Terraformer

## Mission
The FDE Agent is an autonomous "Forward Deployed Engineer" designed to land in a chaotic, legacy client environment and "terraform" it into an AI-Ready state. It bridges the gap between modern AI capabilities and messy enterprise reality.

## Architecture

The system functions as a loop of **Discovery -> Sandboxing -> Adaptation**.

### 1. The Core (Brain) - `src/core`
- **LangGraph State Machine:** Manages the lifecycle of a deployment mission.
- **Planner:** Breaks down vague objectives ("Fix the data pipeline") into executable steps.

### 2. The Workshop (Hands) - `src/sandbox`
- **Daytona Integration:** The agent *never* executes untested code on the client's production machine.
- **Workflow:**
    1.  Clone client repo/schema into Daytona container.
    2.  Install dependencies (finding workarounds for legacy systems).
    3.  Run "Probe" scripts to understand data structure.

### 3. The Universal Adapter - `src/connectors`
- **FastMCP (Model Context Protocol):**
    - The agent builds custom MCP servers on the fly to wrap legacy tools.
    - Example: Wraps a CLI-only internal tool into a structured JSON-RPC API for the AI.

### 4. The Memory (Knowledge) - `src/memory`
- **Postgres + pgvector:** Stores semantic understanding of the environment (e.g., "Table `T_99` contains Customer Emails").
- **ClickHouse:** Observability logs for every action taken by the agent.

### 5. The Eyes - `src/vision`
- Visual encoder to read architecture diagrams, error screenshots, and UI layouts to correlate with code/data.

## Usage

```bash
# Initialize the agent in a target directory
fde init ./target-workspace

# Run a terraforming mission
fde mission --objective "Map the database schema and create a clean cleaning pipeline"
```
