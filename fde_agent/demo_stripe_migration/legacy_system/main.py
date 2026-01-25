"""
Legacy E-Commerce API - Old School Edition

This is intentionally a basic, human-only API with no AI agent support.
Plain JSON responses, no schema discovery, email required for checkout.

This will be modernized by the FDE Agent to add ACP (AI Commerce Protocol) support.
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from models import CheckoutRequest
from database import get_all_products, get_product_by_id, create_order

app = FastAPI(
    title="Legacy E-Commerce API",
    description="Old school e-commerce API - no AI support",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    """Basic health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}


@app.get("/products")
def list_products():
    """
    Get all products.
    Returns plain JSON array - no pagination, no filtering, no schema.
    """
    products = get_all_products()
    return products


@app.get("/products/{product_id}")
def get_product(product_id: str):
    """
    Get a single product by ID.
    Returns 404 if not found - basic error handling.
    """
    product = get_product_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/checkout")
def checkout(request: CheckoutRequest):
    """
    Process a checkout.

    Old school approach:
    - Requires email (not AI-agent friendly)
    - No payment integration
    - No order confirmation webhook
    - Just creates an order and returns it
    """
    # Basic validation
    if not request.email or "@" not in request.email:
        raise HTTPException(status_code=400, detail="Valid email required")

    if request.quantity < 1:
        raise HTTPException(status_code=400, detail="Quantity must be at least 1")

    # Create the order
    order = create_order(
        email=request.email,
        product_id=request.product_id,
        quantity=request.quantity,
    )

    if not order:
        raise HTTPException(status_code=404, detail="Product not found")

    # Return basic confirmation - no fancy response
    return {
        "message": "Order created successfully",
        "order": order,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
