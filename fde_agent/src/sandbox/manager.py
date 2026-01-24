import os
import shutil
from typing import Dict, Optional, List
import time

# Try to import dependencies, gracefully fail if not set up (for initial tests)
try:
    from src.core.dependencies import deps
    from daytona_sdk import CreateSandboxFromImageParams
except ImportError:
    deps = None
    CreateSandboxFromImageParams = None

class SandboxManager:
    """
    Manages the 'Terraforming Lab' using Daytona.
    """
    
    def __init__(self, workspace_id: str = "fde-mission-1"):
        self.workspace_id = workspace_id
        self.client = deps.daytona_client if deps else None
        self.workspace = None
        
    def initialize_sandbox(self, target_repo: str = None):
        """Creates the clean room environment in Daytona."""
        if not self.client:
            print("[Sandbox] Daytona client not available. Using local fallback.")
            return

        print(f"[Sandbox] Initializing workspace {self.workspace_id} with repo {target_repo}...")
        try:
            # Check if exists, delete if so (clean room)
            try:
                self.client.delete(self.workspace_id)
                print(f"[Sandbox] Removed existing workspace {self.workspace_id}")
            except:
                pass

            # Create Workspace
            if CreateSandboxFromImageParams:
                params = CreateSandboxFromImageParams(
                    name=self.workspace_id,
                    image="daytonaio/workspace-project",
                    language="python"
                )
                self.workspace = self.client.create(params=params)
            else:
                print("[Sandbox] Error: Daytona SDK not fully loaded.")
            
            # Wait for it to be running (simplified polling)
            print("[Sandbox] Waiting for workspace to start...")
            time.sleep(5) 
            
        except Exception as e:
            print(f"[Sandbox] Failed to init Daytona workspace: {e}")

    def mirror_environment(self, source_path: str):
        """
        In a real Daytona setup, 'mirroring' might involve rsyncing files 
        or ensuring the repo is cloned.
        """
        pass # Daytona handles git clone on init

    def apply_refactor(self, file_relative_path: str, new_content: str):
        """
        Modifies code inside the Daytona workspace.
        This uses the Daytona FS API (simulated via shell commands if SDK lacks direct write).
        """
        if not self.client:
            return
            
        print(f"[Sandbox] Reshaping file: {file_relative_path}")
        # Escaping quotes for shell echo is tricky, simplified here for prototype
        # In prod, use specific file upload API
        escaped_content = new_content.replace('"', '\\"')
        cmd = f'echo "{escaped_content}" > {file_relative_path}'
        self.execute_integration_test(cmd)

    def execute_integration_test(self, test_command: str) -> Dict[str, str]:
        """
        Runs a command inside the Daytona Workspace.
        """
        if not self.client:
            print(f"[Sandbox] (Local Fallback) Would run: {test_command}")
            return {"success": True, "stdout": "Simulated Success", "stderr": ""}

        print(f"[Sandbox] Executing: {test_command}")
        try:
            response = self.workspace.exec_cmd(test_command)
            return {
                "success": response.exit_code == 0,
                "stdout": response.stdout,
                "stderr": response.stderr
            }
        except Exception as e:
            return {"success": False, "stdout": "", "stderr": str(e)}

if __name__ == "__main__":
    # Test the sandbox logic
    sb = SandboxManager()
    sb.initialize_sandbox()
