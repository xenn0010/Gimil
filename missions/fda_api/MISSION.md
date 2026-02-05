# Gimil FDE Mission: FDA Adverse Events API

## Objective
Transform the FDA's messy FAERS (FDA Adverse Event Reporting System) open data into a clean, queryable REST API that government health analysts can use.

## The Problem
- Data spread across quarterly zip files
- Multiple CSV formats that changed over time
- Inconsistent column names (DRUGNAME vs drug_name vs DrugName)
- No unified schema
- No API exists (only bulk downloads)

## Data Source
https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html

## Expected Deliverables
1. Data ingestion pipeline (download, extract, normalize)
2. Unified database schema
3. FastAPI REST API with endpoints:
   - GET /drugs - List all drugs with adverse events
   - GET /drugs/{name}/events - Get adverse events for a drug
   - GET /events - Search adverse events
   - GET /stats - Summary statistics
4. API documentation (OpenAPI/Swagger)
5. Docker deployment

## Success Criteria
- Can query "What adverse events are reported for Ozempic?"
- Response time < 500ms
- Data updated quarterly (automated pipeline)
