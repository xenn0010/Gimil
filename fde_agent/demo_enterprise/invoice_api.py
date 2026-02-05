"""
Invoice API Server
REST API for other agents to access the cleaned invoice data.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
import os
import uvicorn

# Database path
DB_PATH = os.path.join(os.path.dirname(__file__), "enterprise_clean.db")

app = FastAPI(
    title="Enterprise Invoice API",
    description="API for accessing cleaned and normalized invoice data. Built by Gimil FDE Agent.",
    version="1.0.0"
)

# Enable CORS for other agents
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models for API responses
class Vendor(BaseModel):
    id: int
    name: str
    address: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    is_active: bool


class LineItem(BaseModel):
    id: int
    description: str
    quantity: int
    unit_price: float
    total: float


class Invoice(BaseModel):
    id: int
    invoice_number: str
    vendor_id: int
    vendor_name: str
    invoice_date: str
    subtotal: float
    tax: float
    total: float
    status: str
    due_date: Optional[str]
    notes: Optional[str]
    line_items: Optional[List[LineItem]] = None


class InvoiceSummary(BaseModel):
    total_invoices: int
    total_value: float
    paid_count: int
    pending_count: int
    overdue_count: int
    vendor_count: int


class AnalysisResult(BaseModel):
    summary: InvoiceSummary
    top_vendors: List[dict]
    monthly_breakdown: List[dict]
    pending_invoices: List[Invoice]


def get_db():
    """Get database connection"""
    if not os.path.exists(DB_PATH):
        raise HTTPException(status_code=500, detail="Database not found. Run database_fixer.py first.")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/")
async def root():
    """API root - returns status and available endpoints"""
    return {
        "status": "online",
        "api": "Enterprise Invoice API",
        "version": "1.0.0",
        "built_by": "Gimil FDE Agent",
        "endpoints": {
            "/vendors": "List all vendors",
            "/invoices": "List all invoices (with filtering)",
            "/invoices/{id}": "Get specific invoice with line items",
            "/summary": "Get invoice summary statistics",
            "/analyze": "Get full analysis for AI agents",
            "/search": "Search invoices by vendor or amount",
        }
    }


@app.get("/vendors", response_model=List[Vendor])
async def list_vendors(active_only: bool = True):
    """List all vendors"""
    conn = get_db()
    cur = conn.cursor()

    if active_only:
        cur.execute("SELECT * FROM vendors WHERE is_active = 1")
    else:
        cur.execute("SELECT * FROM vendors")

    vendors = [dict(row) for row in cur.fetchall()]
    conn.close()
    return vendors


@app.get("/invoices", response_model=List[Invoice])
async def list_invoices(
    status: Optional[str] = None,
    vendor_id: Optional[int] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    limit: int = Query(default=100, le=1000)
):
    """List invoices with optional filtering"""
    conn = get_db()
    cur = conn.cursor()

    query = """
        SELECT i.*, v.name as vendor_name
        FROM invoices i
        JOIN vendors v ON i.vendor_id = v.id
        WHERE 1=1
    """
    params = []

    if status:
        query += " AND i.status = ?"
        params.append(status.upper())

    if vendor_id:
        query += " AND i.vendor_id = ?"
        params.append(vendor_id)

    if min_amount:
        query += " AND i.total >= ?"
        params.append(min_amount)

    if max_amount:
        query += " AND i.total <= ?"
        params.append(max_amount)

    query += " ORDER BY i.invoice_date DESC LIMIT ?"
    params.append(limit)

    cur.execute(query, params)
    invoices = [dict(row) for row in cur.fetchall()]
    conn.close()
    return invoices


@app.get("/invoices/{invoice_id}", response_model=Invoice)
async def get_invoice(invoice_id: int, include_line_items: bool = True):
    """Get a specific invoice with optional line items"""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT i.*, v.name as vendor_name
        FROM invoices i
        JOIN vendors v ON i.vendor_id = v.id
        WHERE i.id = ?
    """, (invoice_id,))

    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Invoice not found")

    invoice = dict(row)

    if include_line_items:
        cur.execute("""
            SELECT * FROM invoice_line_items
            WHERE invoice_id = ?
        """, (invoice_id,))
        invoice["line_items"] = [dict(r) for r in cur.fetchall()]

    conn.close()
    return invoice


@app.get("/summary", response_model=InvoiceSummary)
async def get_summary():
    """Get invoice summary statistics"""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM invoices")
    total_invoices = cur.fetchone()[0]

    cur.execute("SELECT COALESCE(SUM(total), 0) FROM invoices")
    total_value = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM invoices WHERE status = 'PAID'")
    paid_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM invoices WHERE status = 'PENDING'")
    pending_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM invoices WHERE status = 'OVERDUE'")
    overdue_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM vendors WHERE is_active = 1")
    vendor_count = cur.fetchone()[0]

    conn.close()

    return InvoiceSummary(
        total_invoices=total_invoices,
        total_value=total_value,
        paid_count=paid_count,
        pending_count=pending_count,
        overdue_count=overdue_count,
        vendor_count=vendor_count
    )


@app.get("/analyze", response_model=AnalysisResult)
async def analyze_for_agent():
    """
    Comprehensive analysis endpoint for AI agents.
    Returns all data needed for financial analysis in one call.
    """
    conn = get_db()
    cur = conn.cursor()

    # Summary
    summary = await get_summary()

    # Top vendors by total spend
    cur.execute("""
        SELECT v.name, COUNT(i.id) as invoice_count, SUM(i.total) as total_spend
        FROM vendors v
        JOIN invoices i ON v.id = i.vendor_id
        GROUP BY v.id
        ORDER BY total_spend DESC
        LIMIT 5
    """)
    top_vendors = [{"name": r[0], "invoice_count": r[1], "total_spend": r[2]} for r in cur.fetchall()]

    # Monthly breakdown
    cur.execute("""
        SELECT strftime('%Y-%m', invoice_date) as month,
               COUNT(*) as count,
               SUM(total) as total
        FROM invoices
        GROUP BY month
        ORDER BY month DESC
        LIMIT 12
    """)
    monthly = [{"month": r[0], "count": r[1], "total": r[2]} for r in cur.fetchall()]

    # Pending invoices for follow-up
    cur.execute("""
        SELECT i.*, v.name as vendor_name
        FROM invoices i
        JOIN vendors v ON i.vendor_id = v.id
        WHERE i.status = 'PENDING'
        ORDER BY i.total DESC
    """)
    pending = [dict(row) for row in cur.fetchall()]

    conn.close()

    return AnalysisResult(
        summary=summary,
        top_vendors=top_vendors,
        monthly_breakdown=monthly,
        pending_invoices=pending
    )


@app.get("/search")
async def search_invoices(
    q: str = Query(..., description="Search query"),
    search_type: str = Query(default="all", description="Search type: vendor, amount, all")
):
    """Search invoices by vendor name or amount range"""
    conn = get_db()
    cur = conn.cursor()

    results = []

    if search_type in ["vendor", "all"]:
        cur.execute("""
            SELECT i.*, v.name as vendor_name
            FROM invoices i
            JOIN vendors v ON i.vendor_id = v.id
            WHERE v.name LIKE ?
        """, (f"%{q}%",))
        results.extend([dict(row) for row in cur.fetchall()])

    if search_type in ["amount", "all"]:
        try:
            amount = float(q.replace("$", "").replace(",", ""))
            cur.execute("""
                SELECT i.*, v.name as vendor_name
                FROM invoices i
                JOIN vendors v ON i.vendor_id = v.id
                WHERE i.total BETWEEN ? AND ?
            """, (amount * 0.9, amount * 1.1))
            results.extend([dict(row) for row in cur.fetchall()])
        except ValueError:
            pass

    conn.close()

    # Deduplicate
    seen = set()
    unique_results = []
    for r in results:
        if r["id"] not in seen:
            seen.add(r["id"])
            unique_results.append(r)

    return {"query": q, "results": unique_results, "count": len(unique_results)}


@app.post("/import-from-vision")
async def import_extracted_invoice(invoice_data: dict):
    """
    Import an invoice extracted by vision AI.
    This endpoint receives structured data from the invoice extractor.
    """
    conn = get_db()
    cur = conn.cursor()

    try:
        # Find or create vendor
        vendor_name = invoice_data.get("vendor_name", "Unknown Vendor")
        cur.execute("SELECT id FROM vendors WHERE name = ?", (vendor_name,))
        row = cur.fetchone()

        if row:
            vendor_id = row[0]
        else:
            cur.execute("INSERT INTO vendors (name) VALUES (?)", (vendor_name,))
            vendor_id = cur.lastrowid

        # Insert invoice
        cur.execute("""
            INSERT INTO invoices (invoice_number, vendor_id, invoice_date, subtotal, tax, total, status, source_file)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            invoice_data.get("invoice_number", f"IMPORTED-{vendor_id}"),
            vendor_id,
            invoice_data.get("date", "2024-01-01"),
            invoice_data.get("subtotal", 0),
            invoice_data.get("tax", 0),
            invoice_data.get("total", 0),
            invoice_data.get("status", "PENDING"),
            invoice_data.get("source_file", "")
        ))
        invoice_id = cur.lastrowid

        # Insert line items
        for item in invoice_data.get("line_items", []):
            cur.execute("""
                INSERT INTO invoice_line_items (invoice_id, description, quantity, unit_price, total)
                VALUES (?, ?, ?, ?, ?)
            """, (
                invoice_id,
                item.get("description", "Item"),
                item.get("quantity", 1),
                item.get("unit_price", 0),
                item.get("unit_price", 0) * item.get("quantity", 1)
            ))

        conn.commit()
        conn.close()

        return {"success": True, "invoice_id": invoice_id, "message": f"Imported invoice {invoice_id}"}

    except Exception as e:
        conn.rollback()
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))


def start_server(host: str = "0.0.0.0", port: int = 8090):
    """Start the API server"""
    print(f"\nStarting Invoice API server on http://{host}:{port}")
    print(f"Documentation: http://{host}:{port}/docs")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_server()
