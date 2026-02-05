from langchain_core.tools import tool
from src.sandbox.manager import SandboxManager

# Singleton sandbox instance for the agent
sandbox = SandboxManager(workspace_id="fde-agent-sandbox")

@tool
def run_in_sandbox(command: str) -> str:
    """
    Executes a shell command inside the isolated Daytona Sandbox environment.
    Use this for running scripts, installing packages, or exploring the repo.
    """
    # Ensure sandbox exists (lazy init)
    if not sandbox.workspace:
        # Check if we can init (might need params or rely on pre-init)
        # For now, we assume agent init handled it or we try:
        try:
            sandbox.initialize_sandbox()
        except Exception as e:
            return f"Failed to initialize sandbox: {e}"

    result = sandbox.execute_integration_test(command)
    if result["success"]:
        return result["stdout"]
    else:
        return f"Error (Exit Code {result.get('exit_code', '?')}): {result['stderr']}"
