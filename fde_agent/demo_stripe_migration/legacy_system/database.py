"""
Legacy in-memory database for e-commerce system.
Simple dictionary-based storage - no ORM, no persistence.
"""

from typing import Dict, List, Optional
from datetime import datetime
import uuid

# In-memory product catalog - AI/ML themed products priced in USDC
PRODUCTS: Dict[str, dict] = {
    "prod_001": {
        "id": "prod_001",
        "name": "AI Training Credits",
        "description": "100 GPU hours for training your ML models",
        "price": 50.00,
        "currency": "USDC",
        "in_stock": True,
    },
    "prod_002": {
        "id": "prod_002",
        "name": "Data Labeling Service",
        "description": "Professional data labeling for 1000 samples",
        "price": 25.00,
        "currency": "USDC",
        "in_stock": True,
    },
    "prod_003": {
        "id": "prod_003",
        "name": "Model Hosting Monthly",
        "description": "Host your ML model with auto-scaling for 1 month",
        "price": 100.00,
        "currency": "USDC",
        "in_stock": True,
    },
}

# In-memory order storage
ORDERS: Dict[str, dict] = {}


def get_all_products() -> List[dict]:
    """Get all products from the catalog."""
    return list(PRODUCTS.values())


def get_product_by_id(product_id: str) -> Optional[dict]:
    """Get a single product by ID."""
    return PRODUCTS.get(product_id)


def create_order(email: str, product_id: str, quantity: int) -> dict:
    """Create a new order. Very basic - no validation, no payment."""
    product = PRODUCTS.get(product_id)
    if not product:
        return None

    order_id = f"order_{uuid.uuid4().hex[:8]}"
    total = product["price"] * quantity

    order = {
        "id": order_id,
        "email": email,
        "product_id": product_id,
        "product_name": product["name"],
        "quantity": quantity,
        "unit_price": product["price"],
        "total": total,
        "currency": "USDC",
        "status": "pending",
        "created_at": datetime.utcnow().isoformat(),
    }

    ORDERS[order_id] = order
    return order


def get_order_by_id(order_id: str) -> Optional[dict]:
    """Get an order by ID."""
    return ORDERS.get(order_id)
