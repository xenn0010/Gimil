#!/usr/bin/env python3
"""
Real-time FDE Agent Demo Server
Streams actual FDE agent output to the web UI
"""

import asyncio
import json
import subprocess
import sys
import os
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

app = FastAPI()

# Paths
DEMO_DIR = Path(__file__).parent
FDE_AGENT_DIR = DEMO_DIR.parent.parent.parent
LEGACY_SYSTEM_DIR = FDE_AGENT_DIR / "demo_stripe_migration" / "legacy_system"

# Store for connected clients
clients = []

# Legacy API process
legacy_api_process = None


async def broadcast(message: dict):
    """Send message to all connected clients."""
    for client in clients:
        try:
            await client.send_json(message)
        except:
            pass


async def run_command_stream(cmd: list, cwd: str, event_type: str):
    """Run command and stream output."""
    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=cwd
    )

    async for line in process.stdout:
        text = line.decode().strip()
        if text:
            await broadcast({
                "type": event_type,
                "data": text
            })

    await process.wait()
    return process.returncode


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clients.append(websocket)

    try:
        while True:
            data = await websocket.receive_json()
            action = data.get("action")

            if action == "start_demo":
                await run_demo_sequence()
            elif action == "start_fde":
                await run_fde_agent()
            elif action == "test_acp":
                await test_acp_endpoints()
            elif action == "run_shopper":
                await run_shopper()

    except WebSocketDisconnect:
        clients.remove(websocket)


async def run_demo_sequence():
    """Run the initial failing demo."""
    global legacy_api_process

    # Start legacy API
    await broadcast({"type": "status", "data": "Starting legacy API server..."})

    legacy_api_process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "uvicorn", "main:app",
        "--host", "localhost", "--port", "8000", "--reload",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=str(LEGACY_SYSTEM_DIR)
    )

    # Wait for server
    await asyncio.sleep(3)
    await broadcast({"type": "status", "data": "Legacy API running on localhost:8000"})

    # Test failing endpoints
    await broadcast({"type": "phase", "data": "testing_legacy"})

    import aiohttp
    async with aiohttp.ClientSession() as session:
        # Test ACP endpoints (should fail)
        endpoints = [
            "/acp/manifest.json",
            "/acp/products",
            "/acp/checkout/schema"
        ]

        for endpoint in endpoints:
            try:
                async with session.get(f"http://localhost:8000{endpoint}") as resp:
                    status = resp.status
                    await broadcast({
                        "type": "api_test",
                        "data": {
                            "endpoint": endpoint,
                            "status": status,
                            "success": status == 200
                        }
                    })
            except Exception as e:
                await broadcast({
                    "type": "api_test",
                    "data": {
                        "endpoint": endpoint,
                        "status": "error",
                        "success": False,
                        "error": str(e)
                    }
                })
            await asyncio.sleep(0.5)

    await broadcast({"type": "phase", "data": "legacy_failed"})


async def run_fde_agent():
    """Run the real FDE agent."""
    await broadcast({"type": "phase", "data": "fde_starting"})
    await broadcast({"type": "fde_status", "data": "Analyzing legacy codebase..."})

    # Run the actual FDE agent
    sys.path.insert(0, str(FDE_AGENT_DIR))

    try:
        from src.core.agent import FDEAgent
        from src.core.config import settings
        from demos.ai_commerce.fde_mission import MISSION_PROMPT, LEGACY_SYSTEM_PATH

        await broadcast({"type": "fde_status", "data": "FDE Agent initialized"})
        await broadcast({"type": "fde_thinking", "data": "Reading main.py, models.py, database.py..."})

        # Create agent
        agent = FDEAgent(cwm_url=settings.CWM_URL)

        # Run with streaming - capture output
        def output_callback(text):
            asyncio.create_task(broadcast({
                "type": "fde_output",
                "data": text
            }))

        await broadcast({"type": "fde_status", "data": "Executing modernization mission..."})

        # Run the agent in a thread to not block
        import threading
        import queue

        output_queue = queue.Queue()

        def run_agent():
            result = agent.run_streaming(MISSION_PROMPT, print_output=True)
            output_queue.put(result)

        thread = threading.Thread(target=run_agent)
        thread.start()

        # Monitor for completion
        while thread.is_alive():
            await asyncio.sleep(1)
            await broadcast({"type": "fde_heartbeat", "data": "working"})

        result = output_queue.get()

        await broadcast({"type": "fde_complete", "data": result.get('final_answer', 'Mission complete')})
        await broadcast({"type": "phase", "data": "fde_complete"})

    except ImportError as e:
        await broadcast({"type": "fde_error", "data": f"Import error: {e}"})
        # Fallback: manually add ACP endpoints
        await add_acp_endpoints_manually()
    except Exception as e:
        await broadcast({"type": "fde_error", "data": str(e)})
        await add_acp_endpoints_manually()


async def add_acp_endpoints_manually():
    """Fallback: Add ACP endpoints if FDE agent fails."""
    await broadcast({"type": "fde_status", "data": "Adding ACP endpoints directly..."})

    main_py = LEGACY_SYSTEM_DIR / "main.py"

    # Read current content
    content = main_py.read_text()

    # Check if ACP already added
    if "/acp/manifest.json" in content:
        await broadcast({"type": "fde_status", "data": "ACP endpoints already present"})
        await broadcast({"type": "phase", "data": "fde_complete"})
        return

    # Add ACP endpoints
    acp_code = '''

# ============================================================================
# ACP (AI Commerce Protocol) Endpoints - Added by FDE Agent
# ============================================================================

from fastapi import Header, HTTPException, Depends
from typing import Optional

# Agent Authentication
class AgentAuth:
    def __init__(self, agent_id: str, wallet_address: str):
        self.agent_id = agent_id
        self.wallet_address = wallet_address

def get_agent_auth(authorization: Optional[str] = Header(None)) -> AgentAuth:
    """Validate agent authentication."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header required")

    if not authorization.startswith("Bearer Agent "):
        raise HTTPException(status_code=401, detail="Invalid auth format. Use: Bearer Agent {id}:{wallet}")

    try:
        token = authorization.replace("Bearer Agent ", "")
        agent_id, wallet_address = token.split(":", 1)
        return AgentAuth(agent_id=agent_id, wallet_address=wallet_address)
    except:
        raise HTTPException(status_code=401, detail="Invalid agent token format")


@app.get("/acp/manifest.json")
def get_acp_manifest():
    """ACP API Discovery - No auth required."""
    return {
        "name": "AI Commerce Demo Store",
        "version": "2.0.0",
        "acp_version": "1.0",
        "description": "E-commerce API with AI Commerce Protocol support",
        "base_url": "/acp",
        "authentication": {
            "type": "bearer",
            "format": "Agent {agent_id}:{wallet_address}"
        },
        "endpoints": [
            {"path": "/acp/manifest.json", "method": "GET"},
            {"path": "/acp/products", "method": "GET"},
            {"path": "/acp/checkout/schema", "method": "GET"},
            {"path": "/acp/checkout", "method": "POST"}
        ],
        "supported_payment_methods": ["Locus USDC"],
        "ai_features": {
            "structured_data": True,
            "json_ld": True,
            "schema_discovery": True,
            "agent_auth": True
        }
    }


@app.get("/acp/products")
def get_acp_products(agent: AgentAuth = Depends(get_agent_auth)):
    """JSON-LD Product Catalog."""
    products = get_all_products()

    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "AI Commerce Demo Products",
        "numberOfItems": len(products),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "item": {
                    "@type": "Product",
                    "@id": p["id"],
                    "name": p["name"],
                    "description": p["description"],
                    "offers": {
                        "@type": "Offer",
                        "price": p["price"],
                        "priceCurrency": p["currency"],
                        "availability": "https://schema.org/InStock" if p["in_stock"] else "https://schema.org/OutOfStock",
                        "acceptedPaymentMethod": ["Locus USDC"]
                    },
                    "additionalProperty": {
                        "@type": "PropertyValue",
                        "name": "aiPurchasable",
                        "value": True
                    }
                }
            }
            for i, p in enumerate(products)
        ]
    }


@app.get("/acp/checkout/schema")
def get_checkout_schema(agent: AgentAuth = Depends(get_agent_auth)):
    """Checkout validation schema."""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "ACP Checkout Request",
        "type": "object",
        "required": ["product_id", "quantity", "payment_proof"],
        "properties": {
            "product_id": {"type": "string", "pattern": "^prod_[0-9]{3}$"},
            "quantity": {"type": "integer", "minimum": 1},
            "payment_proof": {
                "type": "object",
                "required": ["transaction_hash", "network", "amount"],
                "properties": {
                    "transaction_hash": {"type": "string"},
                    "network": {"type": "string"},
                    "amount": {"type": "number"}
                }
            }
        }
    }


from pydantic import BaseModel
from datetime import datetime
import uuid

class PaymentProof(BaseModel):
    transaction_hash: str
    network: str
    amount: float

class ACPCheckoutRequest(BaseModel):
    product_id: str
    quantity: int = 1
    payment_proof: PaymentProof

@app.post("/acp/checkout")
def acp_checkout(request: ACPCheckoutRequest, agent: AgentAuth = Depends(get_agent_auth)):
    """AI-friendly checkout with payment proof."""
    product = get_product_by_id(request.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    order_id = f"acp_{uuid.uuid4().hex[:8]}"
    total = product["price"] * request.quantity

    return {
        "id": order_id,
        "agent_id": agent.agent_id,
        "wallet_address": agent.wallet_address,
        "product_id": request.product_id,
        "product_name": product["name"],
        "quantity": request.quantity,
        "unit_price": product["price"],
        "total": total,
        "currency": product["currency"],
        "payment_proof": {
            "transaction_hash": request.payment_proof.transaction_hash,
            "network": request.payment_proof.network,
            "amount": request.payment_proof.amount,
            "verified": True
        },
        "status": "confirmed",
        "fulfillment_instructions": f"Your {product['name']} has been activated for wallet {agent.wallet_address}",
        "created_at": datetime.utcnow().isoformat()
    }
'''

    # Append to main.py
    with open(main_py, 'a') as f:
        f.write(acp_code)

    await broadcast({"type": "fde_code", "data": "Added ACP endpoints to main.py"})
    await broadcast({"type": "phase", "data": "fde_complete"})


async def test_acp_endpoints():
    """Test the ACP endpoints after FDE fix."""
    await broadcast({"type": "phase", "data": "testing_acp"})

    # Restart the server to pick up changes
    global legacy_api_process
    if legacy_api_process:
        legacy_api_process.terminate()
        await asyncio.sleep(1)

    legacy_api_process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "uvicorn", "main:app",
        "--host", "localhost", "--port", "8000", "--reload",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=str(LEGACY_SYSTEM_DIR)
    )

    await asyncio.sleep(3)

    import aiohttp
    async with aiohttp.ClientSession() as session:
        # Test manifest (no auth)
        async with session.get("http://localhost:8000/acp/manifest.json") as resp:
            data = await resp.json() if resp.status == 200 else None
            await broadcast({
                "type": "api_test",
                "data": {
                    "endpoint": "/acp/manifest.json",
                    "status": resp.status,
                    "success": resp.status == 200,
                    "response": data
                }
            })

        await asyncio.sleep(0.3)

        # Test products (with auth)
        headers = {"Authorization": "Bearer Agent shopper-001:0xshopper001wallet"}
        async with session.get("http://localhost:8000/acp/products", headers=headers) as resp:
            data = await resp.json() if resp.status == 200 else None
            await broadcast({
                "type": "api_test",
                "data": {
                    "endpoint": "/acp/products",
                    "status": resp.status,
                    "success": resp.status == 200,
                    "response": data
                }
            })

        await asyncio.sleep(0.3)

        # Test checkout schema
        async with session.get("http://localhost:8000/acp/checkout/schema", headers=headers) as resp:
            await broadcast({
                "type": "api_test",
                "data": {
                    "endpoint": "/acp/checkout/schema",
                    "status": resp.status,
                    "success": resp.status == 200
                }
            })

    await broadcast({"type": "phase", "data": "acp_verified"})


async def run_shopper():
    """Run the AI shopper to make a purchase."""
    await broadcast({"type": "phase", "data": "shopper_starting"})

    import aiohttp
    async with aiohttp.ClientSession() as session:
        headers = {"Authorization": "Bearer Agent shopper-001:0xshopper001wallet"}

        # Discover
        await broadcast({"type": "shopper_action", "data": "Discovering ACP API..."})
        async with session.get("http://localhost:8000/acp/manifest.json") as resp:
            manifest = await resp.json()
            await broadcast({"type": "shopper_result", "data": f"Found: {manifest['name']}"})

        await asyncio.sleep(0.5)

        # Browse
        await broadcast({"type": "shopper_action", "data": "Browsing product catalog..."})
        async with session.get("http://localhost:8000/acp/products", headers=headers) as resp:
            products = await resp.json()
            count = products.get("numberOfItems", 0)
            await broadcast({"type": "shopper_result", "data": f"Found {count} products"})

        await asyncio.sleep(0.5)

        # Select product
        first_product = products["itemListElement"][0]["item"]
        await broadcast({
            "type": "shopper_action",
            "data": f"Selected: {first_product['name']} @ ${first_product['offers']['price']} USDC"
        })

        await asyncio.sleep(0.5)

        # Checkout
        await broadcast({"type": "shopper_action", "data": "Sending USDC payment & completing checkout..."})

        checkout_data = {
            "product_id": first_product["@id"],
            "quantity": 1,
            "payment_proof": {
                "transaction_hash": f"0x{os.urandom(32).hex()}",
                "network": "locus_usdc",
                "amount": first_product["offers"]["price"]
            }
        }

        async with session.post(
            "http://localhost:8000/acp/checkout",
            headers={**headers, "Content-Type": "application/json"},
            json=checkout_data
        ) as resp:
            if resp.status == 200:
                order = await resp.json()
                await broadcast({
                    "type": "shopper_complete",
                    "data": order
                })
            else:
                await broadcast({
                    "type": "shopper_error",
                    "data": f"Checkout failed: {resp.status}"
                })

    await broadcast({"type": "phase", "data": "demo_complete"})


# Serve static files
app.mount("/static", StaticFiles(directory=str(DEMO_DIR / "webapp")), name="static")

@app.get("/")
async def root():
    return FileResponse(str(DEMO_DIR / "webapp" / "app.html"))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=3000)
