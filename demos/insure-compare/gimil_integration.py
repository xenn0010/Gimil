"""
Gimil Integration for InsureCompare

This module connects InsureCompare to the Gimil FDE platform.
Gimil monitors for errors, fixes code, and handles feature requests.
"""

import json
import requests
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

@dataclass
class GimilConfig:
    api_key: str
    convex_url: str = "https://industrious-skunk-947.convex.cloud"
    http_url: str = "https://industrious-skunk-947.convex.site"

class GimilBubble:
    """
    Gimil Bubble - appears on both startup and enterprise dashboards.
    Monitors errors, suggests fixes, and handles feature requests.
    """

    def __init__(self, config: GimilConfig, context: str = "startup"):
        self.config = config
        self.context = context  # "startup" or "enterprise"
        self.pending_issues = []
        self.pending_features = []

    def report_error(self, error: Dict[str, Any], source: str = "agent") -> str:
        """Report an error to Gimil for analysis and fixing."""
        issue = {
            "type": "error",
            "source": source,
            "context": self.context,
            "timestamp": datetime.now().isoformat(),
            "error": error,
            "status": "pending_analysis"
        }
        self.pending_issues.append(issue)

        # In production, this would call Gimil API
        print(f"[Gimil] Error reported from {source}: {error.get('error_type', 'Unknown')}")
        print(f"[Gimil] Analyzing issue...")

        return self._analyze_and_fix(issue)

    def request_feature(self, feature: Dict[str, Any], requester: str) -> str:
        """Enterprise or startup can request new features."""
        request = {
            "type": "feature_request",
            "requester": requester,
            "context": self.context,
            "timestamp": datetime.now().isoformat(),
            "feature": feature,
            "status": "pending_review"
        }
        self.pending_features.append(request)

        print(f"[Gimil] Feature request from {requester}: {feature.get('title', 'Untitled')}")

        return self._process_feature_request(request)

    def _analyze_and_fix(self, issue: Dict) -> str:
        """Analyze error and generate fix."""
        error = issue["error"]

        # Detect common data parsing issues
        if "KeyError" in str(error.get("error_type", "")):
            missing_key = error.get("error", "").replace("KeyError: ", "").strip("'\"")
            return self._generate_data_fix(missing_key, error)

        if "TypeError" in str(error.get("error_type", "")):
            return self._generate_type_fix(error)

        if "ValueError" in str(error.get("error_type", "")):
            return self._generate_value_fix(error)

        return "Issue logged. Gimil will investigate and notify when fixed."

    def _generate_data_fix(self, missing_key: str, error: Dict) -> str:
        """Generate fix for missing/wrong key names."""
        # Map common variations
        key_mappings = {
            "monthly_premium": ["premium", "mo_premium", "monthly_cost", "cost"],
            "deductible": ["deduct", "ded", "annual_deductible"],
            "coverage_limit": ["coverage", "limit", "max_coverage"],
            "copay": ["co_pay", "copayment", "office_copay"]
        }

        for standard_key, variations in key_mappings.items():
            if missing_key == standard_key:
                fix = f'''
# Gimil Fix: Handle missing or alternate key names
def get_field(data, primary_key, alternates=None, default=None):
    """Get field with fallback to alternate key names."""
    if primary_key in data:
        return data[primary_key]
    for alt in (alternates or []):
        if alt in data:
            return data[alt]
    return default

# Usage in parse_broker_data:
monthly_premium = get_field(item, "monthly_premium", {variations})
'''
                return fix

        return f"Fix needed for missing key: {missing_key}"

    def _generate_type_fix(self, error: Dict) -> str:
        """Generate fix for type conversion issues."""
        return '''
# Gimil Fix: Robust number parsing for messy broker data
def parse_money(value):
    """Parse money values from various formats."""
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        # Remove $, commas, spaces
        cleaned = value.replace("$", "").replace(",", "").strip()
        return float(cleaned)
    return 0.0

# Usage:
monthly_premium = parse_money(item.get("monthly_premium", item.get("premium", 0)))
'''

    def _generate_value_fix(self, error: Dict) -> str:
        """Generate fix for value parsing issues."""
        return '''
# Gimil Fix: Handle missing optional fields with defaults
def safe_get(data, key, default=0, parser=float):
    """Safely get and parse a field."""
    value = data.get(key)
    if value is None:
        return default
    try:
        if isinstance(value, str):
            value = value.replace("$", "").replace(",", "").strip()
        return parser(value)
    except (ValueError, TypeError):
        return default
'''

    def _process_feature_request(self, request: Dict) -> str:
        """Process feature request and determine action."""
        feature = request["feature"]
        complexity = feature.get("complexity", "medium")

        if complexity == "low":
            return f"[Gimil] Feature '{feature['title']}' queued for implementation. ETA: 1-2 hours."

        if complexity == "medium":
            return f"[Gimil] Feature '{feature['title']}' requires planning. Will provide spec for startup review."

        # High complexity - needs startup input
        return f"[Gimil] Feature '{feature['title']}' is complex. Need to discuss with startup team. Creating ticket..."

    def notify_both_parties(self, message: str, issue_id: str):
        """Notify both startup and enterprise about an update."""
        notification = {
            "issue_id": issue_id,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "targets": ["startup", "enterprise"]
        }
        print(f"[Gimil Notification] {message}")
        return notification

    def get_status(self) -> Dict:
        """Get current Gimil status for dashboard."""
        return {
            "pending_issues": len(self.pending_issues),
            "pending_features": len(self.pending_features),
            "agent_status": "online",
            "last_activity": datetime.now().isoformat()
        }


# Demo: Simulate the full flow
def demo_gimil_flow():
    print("=" * 60)
    print("GIMIL FDE Demo: InsureCompare + BrokerCorp")
    print("=" * 60)

    # Setup
    config = GimilConfig(api_key="fde_demo_key")

    # Startup side Gimil bubble
    startup_gimil = GimilBubble(config, context="startup")

    # Enterprise side Gimil bubble
    enterprise_gimil = GimilBubble(config, context="enterprise")

    # 1. Broker sends messy data, agent fails
    print("\n[1] BrokerCorp sends messy data...")
    from insurance_agent import InsureCompareAgent, MESSY_BROKER_DATA

    agent = InsureCompareAgent(api_key="test")
    result = agent.process_broker_request(MESSY_BROKER_DATA)

    if "error" in result:
        print(f"[InsureCompare] Agent failed: {result['error']}")

        # 2. Gimil catches the error
        print("\n[2] Gimil catches the error...")
        fix = startup_gimil.report_error(result, source="insurance_agent")
        print(f"\n[Gimil Generated Fix]:\n{fix}")

        # 3. Notify both parties
        print("\n[3] Notifying both parties...")
        startup_gimil.notify_both_parties(
            "Data parsing issue detected. Fix generated and ready for review.",
            issue_id="ISS-001"
        )

    # 4. Enterprise requests a feature
    print("\n[4] BrokerCorp requests a new feature...")
    feature_response = enterprise_gimil.request_feature({
        "title": "Support for dental insurance plans",
        "description": "Add dental plan comparison alongside health plans",
        "complexity": "medium",
        "priority": "high"
    }, requester="BrokerCorp")
    print(feature_response)

    # 5. Show Gimil status
    print("\n[5] Gimil Dashboard Status:")
    print(json.dumps(startup_gimil.get_status(), indent=2))


if __name__ == "__main__":
    demo_gimil_flow()
