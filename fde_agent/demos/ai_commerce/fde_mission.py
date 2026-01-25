#!/usr/bin/env python3
"""
FDE Mission: Modernize Legacy E-Commerce API for AI Commerce Protocol (ACP)

This mission instructs the FDE Agent to autonomously add ACP support to a legacy
e-commerce API, making it discoverable and usable by AI shopping agents.

The Agent will:
1. Analyze the legacy code structure
2. Add ACP discovery endpoints (manifest, products with JSON-LD, checkout schema)
3. Add agent authentication (Bearer token format: Agent {id}:{wallet})
4. Test all endpoints
5. Commit changes

Target: demo_stripe_migration/legacy_system/
"""

import time
from pathlib import Path

# Get the absolute path to the legacy system
LEGACY_SYSTEM_PATH = Path(__file__).parent.parent.parent / "demo_stripe_migration" / "legacy_system"

# Mission metadata
MISSION_NAME = "acp-modernization"
MISSION_DESCRIPTION = "Modernize legacy e-commerce API to support AI Commerce Protocol (ACP)"
MISSION_TARGET = str(LEGACY_SYSTEM_PATH)

# ACP Endpoint Specifications
ACP_MANIFEST_SPEC = """
{
  "name": "AI Commerce Demo Store",
  "version": "2.0.0",
  "acp_version": "1.0",
  "description": "E-commerce API with AI Commerce Protocol support",
  "base_url": "/acp",
  "authentication": {
    "type": "bearer",
    "format": "Agent {agent_id}:{wallet_address}",
    "description": "AI agent authentication using agent ID and crypto wallet"
  },
  "endpoints": [
    {
      "path": "/acp/manifest.json",
      "method": "GET",
      "description": "This manifest file for API discovery"
    },
    {
      "path": "/acp/products",
      "method": "GET",
      "description": "JSON-LD product catalog with schema.org markup"
    },
    {
      "path": "/acp/checkout/schema",
      "method": "GET",
      "description": "JSON Schema for checkout request validation"
    },
    {
      "path": "/acp/checkout",
      "method": "POST",
      "description": "AI-friendly checkout with payment proof support"
    }
  ],
  "supported_payment_methods": [
    "Locus USDC"
  ],
  "ai_features": {
    "structured_data": true,
    "json_ld": true,
    "schema_discovery": true,
    "agent_auth": true
  }
}
"""

JSONLD_PRODUCTS_EXAMPLE = """
{
  "@context": "https://schema.org",
  "@type": "ItemList",
  "name": "AI Commerce Demo Products",
  "numberOfItems": 3,
  "itemListElement": [
    {
      "@type": "ListItem",
      "position": 1,
      "item": {
        "@type": "Product",
        "@id": "prod_001",
        "name": "AI Training Credits",
        "description": "100 GPU hours for training your ML models",
        "offers": {
          "@type": "Offer",
          "price": 50.00,
          "priceCurrency": "USDC",
          "availability": "https://schema.org/InStock",
          "acceptedPaymentMethod": ["Locus USDC"]
        },
        "additionalProperty": {
          "@type": "PropertyValue",
          "name": "aiPurchasable",
          "value": true
        }
      }
    }
  ]
}
"""

CHECKOUT_SCHEMA_SPEC = """
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ACP Checkout Request",
  "description": "Schema for AI agent checkout requests",
  "type": "object",
  "required": ["product_id", "quantity", "payment_proof"],
  "properties": {
    "product_id": {
      "type": "string",
      "description": "The product ID to purchase",
      "pattern": "^prod_[0-9]{3}$"
    },
    "quantity": {
      "type": "integer",
      "minimum": 1,
      "maximum": 100,
      "description": "Number of items to purchase"
    },
    "payment_proof": {
      "type": "object",
      "description": "Proof of payment from Locus network",
      "required": ["transaction_hash", "network", "amount"],
      "properties": {
        "transaction_hash": {
          "type": "string",
          "description": "Transaction hash on the payment network"
        },
        "network": {
          "type": "string",
          "enum": ["locus_usdc", "ethereum", "polygon"],
          "description": "Payment network used"
        },
        "amount": {
          "type": "number",
          "description": "Amount paid in the specified currency"
        }
      }
    },
    "agent_metadata": {
      "type": "object",
      "description": "Optional metadata about the purchasing agent",
      "properties": {
        "agent_name": {"type": "string"},
        "agent_version": {"type": "string"},
        "purpose": {"type": "string"}
      }
    }
  }
}
"""

# The main mission prompt for the FDE Agent
MISSION_PROMPT = f"""
You are modernizing a legacy e-commerce API to support the AI Commerce Protocol (ACP).

TARGET DIRECTORY: {LEGACY_SYSTEM_PATH}

CURRENT STATE:
The legacy API has basic endpoints for human users:
- GET /health - Health check
- GET /products - List all products (plain JSON)
- GET /products/{{product_id}} - Get single product
- POST /checkout - Basic checkout (requires email - not AI-friendly)

YOUR MISSION:
Add ACP (AI Commerce Protocol) support so AI shopping agents can:
1. Discover the API capabilities
2. Browse products in structured format (JSON-LD)
3. Understand checkout requirements (JSON Schema)
4. Complete purchases with payment proofs

==============================================================================
PHASE 1: ANALYZE THE LEGACY CODEBASE
==============================================================================

First, read and understand the existing code:
1. Read main.py - Understand the FastAPI app structure
2. Read models.py - Understand the data models
3. Read database.py - Understand the data layer

Take note of:
- How products are structured
- How the checkout currently works
- The FastAPI patterns being used

==============================================================================
PHASE 2: ADD ACP ENDPOINTS TO main.py
==============================================================================

Add the following endpoints to main.py:

1. GET /acp/manifest.json
   - Returns the API manifest for discovery
   - No authentication required (public discovery)
   - Response format:
{ACP_MANIFEST_SPEC}

2. GET /acp/products
   - Returns products in JSON-LD format with schema.org markup
   - Requires agent authentication (see Phase 3)
   - Should convert existing products to JSON-LD format:
{JSONLD_PRODUCTS_EXAMPLE}

3. GET /acp/checkout/schema
   - Returns JSON Schema for checkout validation
   - Requires agent authentication
   - Response format:
{CHECKOUT_SCHEMA_SPEC}

4. POST /acp/checkout
   - AI-friendly checkout that accepts payment proof instead of email
   - Requires agent authentication
   - Request body should match the checkout schema
   - Response should include:
     - order_id
     - status: "confirmed"
     - confirmation of payment proof received
     - Delivery/fulfillment instructions

==============================================================================
PHASE 3: ADD AGENT AUTHENTICATION
==============================================================================

Implement agent authentication middleware or dependency:

Authentication Format:
- Header: Authorization: Bearer Agent {{agent_id}}:{{wallet_address}}
- Example: Authorization: Bearer Agent ai-shopper-001:0x1234...abcd

Implementation:
1. Create a dependency function that:
   - Extracts the Authorization header
   - Validates it starts with "Bearer Agent "
   - Parses out the agent_id and wallet_address
   - Returns an AgentAuth object or raises 401

2. Add a new model in models.py:
   ```python
   class AgentAuth(BaseModel):
       agent_id: str
       wallet_address: str
   ```

3. Apply the auth dependency to:
   - GET /acp/products
   - GET /acp/checkout/schema
   - POST /acp/checkout

Note: GET /acp/manifest.json should NOT require authentication (public discovery)

==============================================================================
PHASE 4: ADD ACP CHECKOUT MODEL
==============================================================================

Add new models to models.py for ACP checkout:

```python
class PaymentProof(BaseModel):
    transaction_hash: str
    network: str  # locus_usdc, ethereum, polygon
    amount: float

class AgentMetadata(BaseModel):
    agent_name: Optional[str] = None
    agent_version: Optional[str] = None
    purpose: Optional[str] = None

class ACPCheckoutRequest(BaseModel):
    product_id: str
    quantity: int = 1
    payment_proof: PaymentProof
    agent_metadata: Optional[AgentMetadata] = None

class ACPOrder(BaseModel):
    id: str
    agent_id: str
    wallet_address: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    total: float
    currency: str
    payment_proof: PaymentProof
    status: str
    fulfillment_instructions: str
    created_at: str
```

==============================================================================
PHASE 5: UPDATE DATABASE FUNCTIONS
==============================================================================

Add a new function to database.py for ACP orders:

```python
def create_acp_order(
    agent_id: str,
    wallet_address: str,
    product_id: str,
    quantity: int,
    payment_proof: dict
) -> dict:
    # Similar to create_order but for AI agents
    # Include payment_proof in the order
    # Add fulfillment_instructions for the agent
```

==============================================================================
PHASE 6: TEST ALL ENDPOINTS
==============================================================================

Create test requests to verify everything works:

1. Test manifest discovery:
   curl http://localhost:8000/acp/manifest.json

2. Test products (with auth):
   curl -H "Authorization: Bearer Agent test-agent:0xtest123" \\
        http://localhost:8000/acp/products

3. Test checkout schema (with auth):
   curl -H "Authorization: Bearer Agent test-agent:0xtest123" \\
        http://localhost:8000/acp/checkout/schema

4. Test checkout (with auth):
   curl -X POST \\
        -H "Authorization: Bearer Agent test-agent:0xtest123" \\
        -H "Content-Type: application/json" \\
        -d '{{"product_id": "prod_001", "quantity": 1, "payment_proof": {{"transaction_hash": "0xabc123", "network": "locus_usdc", "amount": 50.00}}}}' \\
        http://localhost:8000/acp/checkout

==============================================================================
PHASE 7: COMMIT CHANGES
==============================================================================

Once everything is working:
1. Review all changes
2. Stage the modified files: git add main.py models.py database.py
3. Commit with message: "feat(acp): Add AI Commerce Protocol support

- Add GET /acp/manifest.json for API discovery
- Add GET /acp/products with JSON-LD schema.org markup
- Add GET /acp/checkout/schema for checkout validation
- Add POST /acp/checkout for AI-friendly checkout with payment proof
- Add agent authentication (Bearer Agent {{id}}:{{wallet}})
- Add new models for ACP checkout and payment proofs"

==============================================================================
SUCCESS CRITERIA
==============================================================================

The mission is complete when:
[ ] GET /acp/manifest.json returns valid JSON manifest
[ ] GET /acp/products returns JSON-LD formatted product list
[ ] GET /acp/checkout/schema returns valid JSON Schema
[ ] POST /acp/checkout accepts payment proofs and returns order
[ ] All ACP endpoints (except manifest) require agent authentication
[ ] 401 is returned for missing/invalid authentication
[ ] Changes are committed to git

==============================================================================
IMPORTANT NOTES
==============================================================================

- DO NOT modify the existing legacy endpoints (they should still work)
- DO maintain backward compatibility
- DO use proper HTTP status codes (200, 400, 401, 404)
- DO include helpful error messages
- DO follow existing code patterns in the codebase
- DO NOT install new dependencies if possible (use existing FastAPI/Pydantic)

BEGIN THE MODERNIZATION NOW.
"""


def run():
    """Run the FDE mission to modernize the legacy API."""
    print("""
    ╔═══════════════════════════════════════════════════════════════════╗
    ║     FDE MISSION: AI COMMERCE PROTOCOL MODERNIZATION               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                   ║
    ║  Target: Legacy E-Commerce API                                    ║
    ║  Goal: Add ACP (AI Commerce Protocol) Support                     ║
    ║                                                                   ║
    ║  The FDE Agent Will:                                              ║
    ║    1. Analyze the legacy code structure                           ║
    ║    2. Add /acp/manifest.json - API discovery                      ║
    ║    3. Add /acp/products - JSON-LD product catalog                 ║
    ║    4. Add /acp/checkout/schema - Checkout validation              ║
    ║    5. Add /acp/checkout - AI-friendly checkout                    ║
    ║    6. Add agent authentication (Bearer Agent id:wallet)           ║
    ║    7. Test all endpoints                                          ║
    ║    8. Commit changes                                              ║
    ║                                                                   ║
    ║  This enables AI shopping agents to:                              ║
    ║    - Discover the API capabilities                                ║
    ║    - Browse products with structured data                         ║
    ║    - Complete purchases with payment proofs                       ║
    ║                                                                   ║
    ╚═══════════════════════════════════════════════════════════════════╝
    """)

    # Import FDE Agent
    try:
        from src.core.agent import FDEAgent
        from src.core.config import settings
    except ImportError:
        print("ERROR: Could not import FDE Agent.")
        print("Make sure you're running from the fde_agent directory.")
        print("\nUsage:")
        print("  cd fde_agent")
        print("  python -m demos.ai_commerce.fde_mission")
        return

    # Verify the target directory exists
    if not LEGACY_SYSTEM_PATH.exists():
        print(f"ERROR: Legacy system not found at {LEGACY_SYSTEM_PATH}")
        print("Please ensure the legacy system is set up first.")
        return

    print(f"\nTarget Directory: {LEGACY_SYSTEM_PATH}")
    print(f"Mission: {MISSION_DESCRIPTION}")
    print("\n" + "=" * 70)
    print("STARTING FDE AGENT")
    print("=" * 70)

    # Create and run the agent
    agent = FDEAgent(cwm_url=settings.CWM_URL)

    start_time = time.time()
    result = agent.run_streaming(MISSION_PROMPT, print_output=True)
    elapsed = time.time() - start_time

    print("\n" + "=" * 70)
    print(f"MISSION COMPLETE (took {elapsed:.1f}s)")
    print("=" * 70)
    print(result.get('final_answer', 'No final answer returned'))

    # Verification
    print("\n" + "=" * 70)
    print("VERIFICATION")
    print("=" * 70)

    verify_acp_implementation()


def verify_acp_implementation():
    """Verify the ACP implementation by checking the files."""
    main_py = LEGACY_SYSTEM_PATH / "main.py"

    if not main_py.exists():
        print("ERROR: main.py not found")
        return False

    # Check if ACP endpoints were added
    content = main_py.read_text()

    checks = [
        ("/acp/manifest.json", "Manifest endpoint"),
        ("/acp/products", "Products JSON-LD endpoint"),
        ("/acp/checkout/schema", "Checkout schema endpoint"),
        ("/acp/checkout", "ACP checkout endpoint"),
        ("AgentAuth", "Agent authentication"),
    ]

    all_passed = True
    for pattern, description in checks:
        if pattern in content:
            print(f"  [PASS] {description}")
        else:
            print(f"  [FAIL] {description} not found")
            all_passed = False

    # Check if models were added
    models_py = LEGACY_SYSTEM_PATH / "models.py"
    if models_py.exists():
        models_content = models_py.read_text()
        model_checks = [
            ("PaymentProof", "PaymentProof model"),
            ("ACPCheckoutRequest", "ACP checkout request model"),
            ("AgentAuth", "AgentAuth model"),
        ]
        for pattern, description in model_checks:
            if pattern in models_content:
                print(f"  [PASS] {description}")
            else:
                print(f"  [FAIL] {description} not found")
                all_passed = False

    return all_passed


def get_mission_prompt() -> str:
    """Return the mission prompt for use by other scripts."""
    return MISSION_PROMPT


def get_mission_metadata() -> dict:
    """Return mission metadata for programmatic access."""
    return {
        "name": MISSION_NAME,
        "description": MISSION_DESCRIPTION,
        "target": MISSION_TARGET,
        "acp_endpoints": [
            {"path": "/acp/manifest.json", "method": "GET", "auth_required": False},
            {"path": "/acp/products", "method": "GET", "auth_required": True},
            {"path": "/acp/checkout/schema", "method": "GET", "auth_required": True},
            {"path": "/acp/checkout", "method": "POST", "auth_required": True},
        ],
        "auth_format": "Bearer Agent {agent_id}:{wallet_address}",
    }


if __name__ == "__main__":
    run()
