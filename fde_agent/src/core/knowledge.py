from typing import Dict, List

class ProviderSpecs:
    """
    Represents the 'Golden Path' requirements of the Provider's Tool.
    The FDE Agent uses this as the target state for the client's infrastructure.
    """
    
    def __init__(self):
        self.tool_name = "Nebula AI Log Analyzer"
        
    def get_requirements(self) -> Dict:
        return {
            "input_format": "JSON",
            "required_fields": ["timestamp", "level", "message", "service_id"],
            "supported_integrations": ["Postgres", "Elasticsearch", "FileStream"],
            "auth_method": "Bearer Token"
        }
        
    def get_integration_test_command(self) -> str:
        """
        The command the agent runs to verify if the client's stack is finally compatible.
        """
        return "python3 check_compatibility.py"

    def get_error_solution_map(self) -> Dict[str, str]:
        """
        Common failure modes known by the Provider.
        """
        return {
            "JSONDecodeError": "The client logs are likely plain text or unstructured. Build a parsing adapter.",
            "KeyError: 'timestamp'": "Client uses a non-standard time column. Map it to 'timestamp'.",
            "ConnectionRefused": "Client firewall or wrong port. Check network config."
        }
