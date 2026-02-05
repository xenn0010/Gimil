"""
FDA Adverse Events REST API
Clean, queryable API built from FAERS open data.

This API provides structured access to FDA adverse event reports,
transforming messy government data into developer-friendly endpoints.
"""

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import sqlite3
from pathlib import Path
from contextlib import contextmanager

# ============================================================================
# Configuration
# ============================================================================

DB_PATH = Path("./data/faers.db")

app = FastAPI(
    title="FDA Adverse Events API",
    description="""
    ## Clean API for FDA FAERS Open Data
    
    This API transforms the FDA's messy Adverse Event Reporting System (FAERS) 
    data into a clean, queryable REST interface.
    
    ### Data Source
    [FDA FAERS](https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html)
    
    ### Use Cases
    - Drug safety research
    - Pharmacovigilance analysis
    - Healthcare data journalism
    - Academic research
    
    *Built by Gimil FDE*
    """,
    version="1.0.0",
    contact={
        "name": "Gimil FDE",
        "url": "https://github.com/gimil",
    },
    license_info={
        "name": "Public Domain (Government Data)",
    }
)

# CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# Database Connection
# ============================================================================

@contextmanager
def get_db():
    """Get database connection."""
    if not DB_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Database not initialized. Run the ingestion pipeline first."
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


# ============================================================================
# Response Models
# ============================================================================

class DrugSummary(BaseModel):
    drug_name: str
    total_cases: int
    unique_reactions: int

class AdverseEvent(BaseModel):
    primary_id: Optional[int]
    drug_name: Optional[str]
    reaction_term: Optional[str]
    patient_age: Optional[float]
    patient_sex: Optional[str]
    country: Optional[str]
    event_date: Optional[str]
    report_date: Optional[str]

class DrugEventStats(BaseModel):
    drug_name: str
    reaction_term: str
    report_count: int
    unique_cases: int

class DatabaseStats(BaseModel):
    total_drugs: int
    total_reactions: int
    total_cases: int
    unique_drug_names: int
    unique_reaction_terms: int
    date_range: Dict[str, Optional[str]]
    top_drugs: List[Dict[str, Any]]
    top_reactions: List[Dict[str, Any]]

class PaginatedResponse(BaseModel):
    data: List[Any]
    total: int
    page: int
    per_page: int
    total_pages: int


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", tags=["Health"])
async def root():
    """API health check and info."""
    return {
        "status": "healthy",
        "api": "FDA Adverse Events API",
        "version": "1.0.0",
        "documentation": "/docs",
        "built_by": "Gimil FDE"
    }


@app.get("/stats", response_model=DatabaseStats, tags=["Statistics"])
async def get_statistics():
    """
    Get overall database statistics.
    
    Returns summary information about the adverse events data including
    total counts, date ranges, and top drugs/reactions.
    """
    with get_db() as conn:
        stats = {}
        
        # Total counts
        stats["total_drugs"] = conn.execute(
            "SELECT COUNT(*) FROM drugs"
        ).fetchone()[0]
        
        stats["total_reactions"] = conn.execute(
            "SELECT COUNT(*) FROM reactions"
        ).fetchone()[0]
        
        stats["total_cases"] = conn.execute(
            "SELECT COUNT(DISTINCT primary_id) FROM drugs"
        ).fetchone()[0]
        
        stats["unique_drug_names"] = conn.execute(
            "SELECT COUNT(DISTINCT drug_name) FROM drugs"
        ).fetchone()[0]
        
        stats["unique_reaction_terms"] = conn.execute(
            "SELECT COUNT(DISTINCT reaction_term) FROM reactions"
        ).fetchone()[0]
        
        # Date range
        try:
            date_row = conn.execute("""
                SELECT MIN(event_date), MAX(event_date) 
                FROM demographics
            """).fetchone()
            stats["date_range"] = {
                "earliest": str(date_row[0]) if date_row[0] else None,
                "latest": str(date_row[1]) if date_row[1] else None
            }
        except:
            stats["date_range"] = {"earliest": None, "latest": None}
        
        # Top drugs
        stats["top_drugs"] = [
            {"drug_name": row[0], "report_count": row[1]}
            for row in conn.execute("""
                SELECT drug_name, COUNT(*) as cnt 
                FROM drugs 
                WHERE drug_name IS NOT NULL
                GROUP BY drug_name 
                ORDER BY cnt DESC 
                LIMIT 10
            """).fetchall()
        ]
        
        # Top reactions
        stats["top_reactions"] = [
            {"reaction_term": row[0], "report_count": row[1]}
            for row in conn.execute("""
                SELECT reaction_term, COUNT(*) as cnt 
                FROM reactions 
                WHERE reaction_term IS NOT NULL
                GROUP BY reaction_term 
                ORDER BY cnt DESC 
                LIMIT 10
            """).fetchall()
        ]
        
        return stats


@app.get("/drugs", tags=["Drugs"])
async def list_drugs(
    search: Optional[str] = Query(None, description="Search drug names (partial match)"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=500, description="Results per page")
):
    """
    List all drugs with adverse event reports.
    
    Supports pagination and search by drug name.
    """
    with get_db() as conn:
        offset = (page - 1) * per_page
        
        # Base query
        where_clause = ""
        params = []
        if search:
            where_clause = "WHERE drug_name LIKE ?"
            params.append(f"%{search}%")
        
        # Get total count
        total = conn.execute(f"""
            SELECT COUNT(DISTINCT drug_name) FROM drugs {where_clause}
        """, params).fetchone()[0]
        
        # Get data
        rows = conn.execute(f"""
            SELECT drug_name, COUNT(*) as report_count
            FROM drugs
            {where_clause}
            GROUP BY drug_name
            ORDER BY report_count DESC
            LIMIT ? OFFSET ?
        """, params + [per_page, offset]).fetchall()
        
        data = [{"drug_name": r[0], "report_count": r[1]} for r in rows]
        
        return {
            "data": data,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }


@app.get("/drugs/{drug_name}/events", tags=["Drugs"])
async def get_drug_events(
    drug_name: str,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500)
):
    """
    Get adverse events for a specific drug.
    
    Returns all reported adverse reactions for the specified drug,
    with associated patient demographics.
    """
    with get_db() as conn:
        offset = (page - 1) * per_page
        
        # Check if drug exists
        drug_check = conn.execute(
            "SELECT COUNT(*) FROM drugs WHERE drug_name LIKE ?",
            [f"%{drug_name}%"]
        ).fetchone()[0]
        
        if drug_check == 0:
            raise HTTPException(status_code=404, detail=f"Drug '{drug_name}' not found")
        
        # Get total
        total = conn.execute("""
            SELECT COUNT(*) FROM drugs d
            JOIN reactions r ON d.primary_id = r.primary_id
            WHERE d.drug_name LIKE ?
        """, [f"%{drug_name}%"]).fetchone()[0]
        
        # Get events with demographics
        rows = conn.execute("""
            SELECT 
                d.primary_id,
                d.drug_name,
                r.reaction_term,
                dem.patient_age,
                dem.patient_sex,
                dem.country,
                dem.event_date,
                dem.report_date
            FROM drugs d
            JOIN reactions r ON d.primary_id = r.primary_id
            LEFT JOIN demographics dem ON d.primary_id = dem.primary_id
            WHERE d.drug_name LIKE ?
            ORDER BY dem.report_date DESC
            LIMIT ? OFFSET ?
        """, [f"%{drug_name}%", per_page, offset]).fetchall()
        
        data = [dict(row) for row in rows]
        
        return {
            "drug_name": drug_name,
            "data": data,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }


@app.get("/drugs/{drug_name}/stats", response_model=List[DrugEventStats], tags=["Drugs"])
async def get_drug_stats(
    drug_name: str,
    limit: int = Query(20, ge=1, le=100, description="Number of top reactions to return")
):
    """
    Get statistics for a drug's adverse events.
    
    Returns the most commonly reported adverse reactions for the drug,
    with counts of how many times each was reported.
    """
    with get_db() as conn:
        rows = conn.execute("""
            SELECT 
                d.drug_name,
                r.reaction_term,
                COUNT(*) as report_count,
                COUNT(DISTINCT d.primary_id) as unique_cases
            FROM drugs d
            JOIN reactions r ON d.primary_id = r.primary_id
            WHERE d.drug_name LIKE ?
            GROUP BY d.drug_name, r.reaction_term
            ORDER BY report_count DESC
            LIMIT ?
        """, [f"%{drug_name}%", limit]).fetchall()
        
        if not rows:
            raise HTTPException(status_code=404, detail=f"Drug '{drug_name}' not found")
        
        return [dict(row) for row in rows]


@app.get("/reactions", tags=["Reactions"])
async def list_reactions(
    search: Optional[str] = Query(None, description="Search reaction terms"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500)
):
    """
    List all reported adverse reactions.
    
    Supports search and pagination.
    """
    with get_db() as conn:
        offset = (page - 1) * per_page
        
        where_clause = ""
        params = []
        if search:
            where_clause = "WHERE reaction_term LIKE ?"
            params.append(f"%{search}%")
        
        total = conn.execute(f"""
            SELECT COUNT(DISTINCT reaction_term) FROM reactions {where_clause}
        """, params).fetchone()[0]
        
        rows = conn.execute(f"""
            SELECT reaction_term, COUNT(*) as report_count
            FROM reactions
            {where_clause}
            GROUP BY reaction_term
            ORDER BY report_count DESC
            LIMIT ? OFFSET ?
        """, params + [per_page, offset]).fetchall()
        
        return {
            "data": [{"reaction_term": r[0], "report_count": r[1]} for r in rows],
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }


@app.get("/reactions/{reaction_term}/drugs", tags=["Reactions"])
async def get_drugs_for_reaction(
    reaction_term: str,
    limit: int = Query(50, ge=1, le=500)
):
    """
    Get drugs associated with a specific adverse reaction.
    
    Useful for researching which drugs commonly cause a particular side effect.
    """
    with get_db() as conn:
        rows = conn.execute("""
            SELECT 
                d.drug_name,
                COUNT(*) as report_count,
                COUNT(DISTINCT d.primary_id) as unique_cases
            FROM drugs d
            JOIN reactions r ON d.primary_id = r.primary_id
            WHERE r.reaction_term LIKE ?
            GROUP BY d.drug_name
            ORDER BY report_count DESC
            LIMIT ?
        """, [f"%{reaction_term}%", limit]).fetchall()
        
        if not rows:
            raise HTTPException(status_code=404, detail=f"Reaction '{reaction_term}' not found")
        
        return {
            "reaction_term": reaction_term,
            "drugs": [{"drug_name": r[0], "report_count": r[1], "unique_cases": r[2]} for r in rows]
        }


@app.get("/search", tags=["Search"])
async def search_events(
    drug: Optional[str] = Query(None, description="Drug name (partial match)"),
    reaction: Optional[str] = Query(None, description="Reaction term (partial match)"),
    sex: Optional[str] = Query(None, description="Patient sex (M/F)"),
    country: Optional[str] = Query(None, description="Country code"),
    min_age: Optional[int] = Query(None, description="Minimum patient age"),
    max_age: Optional[int] = Query(None, description="Maximum patient age"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200)
):
    """
    Advanced search across adverse events.
    
    Filter by drug, reaction, patient demographics, and more.
    All filters are combined with AND logic.
    """
    with get_db() as conn:
        conditions = []
        params = []
        
        if drug:
            conditions.append("d.drug_name LIKE ?")
            params.append(f"%{drug}%")
        if reaction:
            conditions.append("r.reaction_term LIKE ?")
            params.append(f"%{reaction}%")
        if sex:
            conditions.append("dem.patient_sex = ?")
            params.append(sex.upper())
        if country:
            conditions.append("dem.country LIKE ?")
            params.append(f"%{country}%")
        if min_age:
            conditions.append("dem.patient_age >= ?")
            params.append(min_age)
        if max_age:
            conditions.append("dem.patient_age <= ?")
            params.append(max_age)
        
        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
        
        # Count total
        count_sql = f"""
            SELECT COUNT(DISTINCT d.primary_id)
            FROM drugs d
            LEFT JOIN reactions r ON d.primary_id = r.primary_id
            LEFT JOIN demographics dem ON d.primary_id = dem.primary_id
            {where_clause}
        """
        total = conn.execute(count_sql, params).fetchone()[0]
        
        # Get data
        offset = (page - 1) * per_page
        data_sql = f"""
            SELECT DISTINCT
                d.primary_id,
                d.drug_name,
                r.reaction_term,
                dem.patient_age,
                dem.patient_sex,
                dem.country,
                dem.event_date,
                dem.report_date
            FROM drugs d
            LEFT JOIN reactions r ON d.primary_id = r.primary_id
            LEFT JOIN demographics dem ON d.primary_id = dem.primary_id
            {where_clause}
            ORDER BY dem.report_date DESC
            LIMIT ? OFFSET ?
        """
        rows = conn.execute(data_sql, params + [per_page, offset]).fetchall()
        
        return {
            "filters": {
                "drug": drug,
                "reaction": reaction,
                "sex": sex,
                "country": country,
                "min_age": min_age,
                "max_age": max_age
            },
            "data": [dict(row) for row in rows],
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }


# ============================================================================
# Run Server
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
