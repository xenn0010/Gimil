# AI Commerce Protocol (ACP) Demo

This demo showcases the FDE Agent autonomously modernizing a legacy e-commerce API to support AI shopping agents through the AI Commerce Protocol.

## Overview

The FDE Agent takes a legacy e-commerce API (human-only, email-based checkout) and adds:

1. **API Discovery** - `/acp/manifest.json` for AI agents to discover capabilities
2. **Structured Data** - `/acp/products` with JSON-LD and schema.org markup
3. **Schema Discovery** - `/acp/checkout/schema` with JSON Schema for validation
4. **AI-Friendly Checkout** - `/acp/checkout` accepting payment proofs instead of emails
5. **Agent Authentication** - Bearer token format: `Agent {id}:{wallet}`

## Files

- `fde_mission.py` - Mission file with instructions for the FDE Agent
- `../demo_stripe_migration/legacy_system/` - Target legacy API to modernize

## Running the Demo

```bash
cd fde_agent
python -m demos.ai_commerce.fde_mission
```

## What the FDE Agent Does

### Phase 1: Analysis
- Reads `main.py`, `models.py`, `database.py`
- Understands the existing API structure

### Phase 2: Add ACP Endpoints
- `GET /acp/manifest.json` - Public discovery endpoint
- `GET /acp/products` - JSON-LD product catalog
- `GET /acp/checkout/schema` - Checkout validation schema
- `POST /acp/checkout` - Payment proof-based checkout

### Phase 3: Add Authentication
- Implements Bearer token authentication
- Format: `Authorization: Bearer Agent {agent_id}:{wallet_address}`
- Applied to all ACP endpoints except manifest

### Phase 4-5: Add Models & Database
- `PaymentProof`, `ACPCheckoutRequest`, `AgentAuth` models
- `create_acp_order()` database function

### Phase 6: Testing
- Tests all endpoints with curl commands
- Verifies authentication works correctly

### Phase 7: Commit
- Commits all changes with descriptive message

## ACP Endpoint Specifications

### GET /acp/manifest.json
Returns API capabilities for discovery.

### GET /acp/products
Returns products in JSON-LD format:
```json
{
  "@context": "https://schema.org",
  "@type": "ItemList",
  "itemListElement": [{
    "@type": "Product",
    "name": "AI Training Credits",
    "offers": {
      "price": 50.00,
      "priceCurrency": "USDC",
      "acceptedPaymentMethod": ["Locus USDC"]
    }
  }]
}
```

### GET /acp/checkout/schema
Returns JSON Schema for checkout validation.

### POST /acp/checkout
Accepts:
```json
{
  "product_id": "prod_001",
  "quantity": 1,
  "payment_proof": {
    "transaction_hash": "0xabc123",
    "network": "locus_usdc",
    "amount": 50.00
  }
}
```

## Authentication

All ACP endpoints (except manifest) require:
```
Authorization: Bearer Agent {agent_id}:{wallet_address}
```

Example:
```
Authorization: Bearer Agent ai-shopper-001:0x1234abcd5678efgh
```

## Use with Stripe Agentic Commerce

This demo is designed for the Stripe Agentic Commerce team to demonstrate:

1. How FDE Agents can autonomously modernize legacy APIs
2. The AI Commerce Protocol pattern for agent-friendly commerce
3. Payment proof integration (compatible with Locus USDC)

## Programmatic Access

```python
from demos.ai_commerce import get_mission_prompt, get_mission_metadata

# Get the full mission prompt
prompt = get_mission_prompt()

# Get metadata about the mission
metadata = get_mission_metadata()
print(metadata['acp_endpoints'])
```
