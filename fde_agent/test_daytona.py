import os
import sys
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))

from src.core.dependencies import deps
from src.sandbox.manager import SandboxManager

def test_daytona_connection():
    print("--- Daytona Connectivity Test ---")
    
    client = deps.daytona_client
    if not client:
        print("FAIL: Daytona Client not initialized. Check DAYTONA_API_KEY in .env")
        return

    print("SUCCESS: Daytona Client initialized.")
    
    sb = SandboxManager(workspace_id="fde-test-connection")
    
    print("Attempting to initialize sandbox (this may take a few seconds)...")
    try:
        # We'll use a very small, public repo for testing
        sb.initialize_sandbox(target_repo="https://github.com/daytonaio/sample-python-repo")
        
        print("SUCCESS: Sandbox initialized.")
        
        print("Running test command 'uname -a'...")
        result = sb.execute_integration_test("uname -a")
        
        if result["success"]:
            print(f"SUCCESS: Command output: {result['stdout']}")
        else:
            print(f"FAIL: Command failed with error: {result['stderr']}")
            
    except Exception as e:
        print(f"FAIL: Unexpected error: {e}")
    finally:
        print("Cleanup: (Optional) You can delete the workspace 'fde-test-connection' via Daytona CLI/Dashboard")

if __name__ == "__main__":
    load_dotenv()
    test_daytona_connection()
