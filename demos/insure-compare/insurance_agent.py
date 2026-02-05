"""
InsureCompare - AI Insurance Plan Comparison Agent
Startup that helps brokers compare insurance plans

This agent has a bug: it fails on messy broker data formats
Gimil will detect and fix this issue
"""

import json
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


def _clean_number(value: Any, field: str = "") -> float:
    """Robustly convert incoming numeric values (possibly strings with $/commas) to float."""
    if value is None:
        # Treat missing numeric fields as zero so downstream logic keeps working
        return 0.0

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        # Remove currency symbols, commas, whitespace and any leading labels
        cleaned = value.strip()
        # Remove any characters that are not digits, dot or minus using regex
        cleaned = re.sub(r"[^0-9.\-]", "", cleaned)
        if cleaned == "":
            return 0.0
        try:
            return float(cleaned)
        except ValueError:
            raise ValueError(f"Cannot parse numeric value from field '{field}': {value}")

    # If we reach here the type is unsupported
    raise TypeError(f"Unsupported type for numeric conversion in field '{field}': {type(value)}")


@dataclass
class InsurancePlan:
    provider: str
    plan_name: str
    monthly_premium: float
    deductible: float
    coverage_limit: float
    copay: float


class InsureCompareAgent:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.plans_cache = {}

    def parse_broker_data(self, raw_data: Dict[str, Any]) -> List[InsurancePlan]:
        """
        Parse broker supplied insurance plan data into a normalized list of
        `InsurancePlan` objects.

        Brokers are unfortunately inconsistent with their data formats. This
        method now handles the following edge-cases gracefully:
        • "premium" used instead of "monthly_premium"
        • Numeric values provided as strings (with $, commas, or spaces)
        • Completely missing optional fields such as "copay"
        • Accidentally provided strings for deductible / coverage_limit
        The function attempts to coerce values to the correct type and falls
        back to sensible defaults when data is missing.
        """
        normalized_plans: List[InsurancePlan] = []

        for idx, item in enumerate(raw_data.get("plans", [])):
            # Extract mandatory textual fields.
            provider: Optional[str] = item.get("provider")
            plan_name: Optional[str] = item.get("plan_name")

            if not provider or not plan_name:
                # Skip plans that lack essential identifying information.
                continue

            # Handle key alias for monthly premium
            premium_raw = item.get("monthly_premium", item.get("premium"))
            monthly_premium = _clean_number(premium_raw, "monthly_premium")

            deductible_raw = item.get("deductible")
            deductible = _clean_number(deductible_raw, "deductible")

            coverage_raw = item.get("coverage_limit")
            coverage_limit = _clean_number(coverage_raw, "coverage_limit")

            copay_raw = item.get("copay")
            copay = _clean_number(copay_raw, "copay") if copay_raw is not None else 0.0

            # Skip any plan that would cause divide-by-zero downstream
            if monthly_premium <= 0:
                # If premium is zero or negative the data is probably bad; skip.
                continue

            normalized_plans.append(
                InsurancePlan(
                    provider=provider,
                    plan_name=plan_name,
                    monthly_premium=monthly_premium,
                    deductible=deductible,
                    coverage_limit=coverage_limit,
                    copay=copay,
                )
            )

        return normalized_plans

    def compare_plans(self, plans: List[InsurancePlan]) -> Dict[str, Any]:
        """Compare plans and return a best-value recommendation."""
        if not plans:
            return {"error": "No valid plans to compare"}

        # Compute a very simple value score.
        scored: List[tuple[float, InsurancePlan]] = []
        for p in plans:
            # Avoid division by zero – already filtered, but double-check.
            if p.monthly_premium == 0:
                continue
            score = (p.coverage_limit / p.monthly_premium) - (p.deductible / 1000)
            scored.append((score, p))

        if not scored:
            return {"error": "No scorable plans found"}

        scored.sort(key=lambda x: x[0], reverse=True)
        best = scored[0][1]

        return {
            "recommended": best.plan_name,
            "provider": best.provider,
            "monthly_premium": best.monthly_premium,
            "reason": f"Best value with ${best.coverage_limit:,.0f} coverage",
        }

    def process_broker_request(self, broker_data: Dict[str, Any]) -> Dict[str, Any]:
        """Main entry point for broker requests."""
        try:
            plans = self.parse_broker_data(broker_data)
            return self.compare_plans(plans)
        except Exception as e:
            # Surface the error details but keep them broker-friendly.
            return {
                "error": str(e),
                "error_type": type(e).__name__,
                "raw_data_sample": str(broker_data)[:200],
            }


# Example of messy broker data that used to cause failures
MESSY_BROKER_DATA = {
    "broker_id": "BRK-2847",
    "client_name": "Johnson Family",
    "plans": [
        {
            "provider": "BlueCross",
            "plan_name": "Gold Plus",
            "premium": "$450.00",  # Wrong key name + string with $
            "deductible": "1500",   # String instead of number
            "coverage_limit": 500000,
            "copay": 25,
        },
        {
            "provider": "Aetna",
            "plan_name": "Premium Select",
            "monthly_premium": 380,
            "deductible": 2000,
            "coverage_limit": "750,000",  # String with comma
            # Missing copay field
        },
        {
            "provider": "United",
            "plan_name": "Family Care",
            "monthly_premium": "$ 520",  # String with space
            "deductible": 1000.00,
            "coverage_limit": 1000000,
            "copay": "30.00",  # String
        },
    ],
}

if __name__ == "__main__":
    agent = InsureCompareAgent(api_key="test")
    result = agent.process_broker_request(MESSY_BROKER_DATA)
    print(json.dumps(result, indent=2))
