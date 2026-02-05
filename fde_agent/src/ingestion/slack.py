from typing import List, Dict
import re

class SlackIngestor:
    """
    Simulates connecting to a company's Slack/Messaging history to find operational workflows.
    """
    
    def __init__(self):
        # In a real app, this would use the Slack API
        self.history = []
        
    def load_dummy_history(self):
        """
        Simulate a chat log where humans discuss a manual workflow.
        """
        self.history = [
            {"user": "Alice", "msg": "The payment server is stuck again."},
            {"user": "Bob", "msg": "Just run the restart script in /ops/scripts/restart_payment.sh"},
            {"user": "Alice", "msg": "Okay, running it with the --force flag."},
            {"user": "Bob", "msg": "Make sure you export ENV=PROD first."},
            {"user": "Alice", "msg": "Done. It's back up."}
        ]
        
    def analyze_workflows(self) -> List[Dict]:
        """
        Uses simple heuristic (or LLM in production) to extract:
        Trigger -> Action -> Context
        """
        discovered_workflows = []
        
        # Heuristic: Look for "run" and script paths
        for i, msg in enumerate(self.history):
            text = msg["msg"]
            script_match = re.search(r'([\w/.]+\.sh)', text)
            if script_match and "run" in text.lower():
                script_path = script_match.group(1)
                
                # Look ahead for flags/env vars
                context_notes = []
                if i + 1 < len(self.history):
                    next_msg = self.history[i+1]["msg"]
                    if "--" in next_msg:
                        context_notes.append(f"Flags detected: {next_msg}")
                if i + 2 < len(self.history):
                    next_next_msg = self.history[i+2]["msg"]
                    if "export" in next_next_msg or "ENV" in next_next_msg:
                        context_notes.append(f"Env vars detected: {next_next_msg}")

                workflow = {
                    "name": "Restart Payment Server",
                    "trigger_intent": "fix stuck server",
                    "script_path": script_path,
                    "required_context": context_notes
                }
                discovered_workflows.append(workflow)
                
        return discovered_workflows
