"""
Legacy Pydantic models for the e-commerce API.
Basic models - no fancy validation, no AI-friendly schemas.
"""

from pydantic import BaseModel
from typing import Optional


class Product(BaseModel):
    """Basic product model."""
    id: str
    name: str
    description: str
    price: float
    currency: str
    in_stock: bool


class CheckoutRequest(BaseModel):
    """
    Old-school checkout request.
    Requires email - not AI-agent friendly at all!
    """
    email: str
    product_id: str
    quantity: int = 1


class Order(BaseModel):
    """Basic order model."""
    id: str
    email: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    total: float
    currency: str
    status: str
    created_at: str
