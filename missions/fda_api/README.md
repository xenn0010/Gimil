# FDA Adverse Events API

> **Built by Gimil FDE**: Transforming messy government open data into a clean, developer-friendly API.

## Overview

This API provides structured access to the FDA's Adverse Event Reporting System (FAERS) data. The original government data is:
- Spread across quarterly ZIP files
- Uses inconsistent column naming across years
- Has no queryable API (only bulk downloads)
- Is difficult for developers and researchers to use

**This API solves that** by providing:
- ✅ Clean REST endpoints
- ✅ Unified schema across all quarters
- ✅ Full-text search on drugs and reactions
- ✅ Pagination for large result sets
- ✅ OpenAPI/Swagger documentation
- ✅ Docker deployment ready

## Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone the project
cd missions/fda_api

# Run data ingestion (first time only)
docker-compose --profile init up data-ingestion

# Start the API
docker-compose up -d fda-api

# Access at http://localhost:8000
```

### Option 2: Local Development

```bash
# Install dependencies
pip install fastapi uvicorn pandas requests

# Run data ingestion
python -m pipeline.ingest

# Start API
python -m api.main
```

## API Endpoints

### Health & Info
- `GET /` - Health check and API info
- `GET /stats` - Database statistics (total drugs, reactions, date range)

### Drugs
- `GET /drugs` - List all drugs with adverse event counts
- `GET /drugs/{name}/events` - Get adverse events for a specific drug
- `GET /drugs/{name}/stats` - Get reaction statistics for a drug

### Reactions
- `GET /reactions` - List all adverse reactions
- `GET /reactions/{term}/drugs` - Get drugs associated with a reaction

### Search
- `GET /search` - Advanced multi-filter search

## Example Queries

### "What adverse events are reported for Ozempic?"

```bash
curl "http://localhost:8000/drugs/OZEMPIC/events?per_page=10"
```

Response:
```json
{
  "drug_name": "OZEMPIC",
  "data": [
    {
      "primary_id": 12345678,
      "drug_name": "OZEMPIC",
      "reaction_term": "Nausea",
      "patient_age": 54.0,
      "patient_sex": "F",
      "country": "US",
      "event_date": "2024-01-15",
      "report_date": "2024-01-20"
    }
  ],
  "total": 15234,
  "page": 1,
  "per_page": 10
}
```

### "What are the most common side effects of Ozempic?"

```bash
curl "http://localhost:8000/drugs/OZEMPIC/stats?limit=5"
```

Response:
```json
[
  {"drug_name": "OZEMPIC", "reaction_term": "Nausea", "report_count": 3421},
  {"drug_name": "OZEMPIC", "reaction_term": "Vomiting", "report_count": 2156},
  {"drug_name": "OZEMPIC", "reaction_term": "Diarrhoea", "report_count": 1834},
  {"drug_name": "OZEMPIC", "reaction_term": "Abdominal pain", "report_count": 1567},
  {"drug_name": "OZEMPIC", "reaction_term": "Constipation", "report_count": 1234}
]
```

### "Which drugs cause liver damage?"

```bash
curl "http://localhost:8000/reactions/HEPATOTOXICITY/drugs?limit=10"
```

### "Search for cases in elderly patients (65+) in the US"

```bash
curl "http://localhost:8000/search?min_age=65&country=US&per_page=20"
```

## Data Pipeline

The ingestion pipeline (`pipeline/ingest.py`) handles:

1. **Download**: Fetches quarterly ZIP files from FDA
2. **Extract**: Unzips to local storage
3. **Normalize**: Maps 50+ column name variations to unified schema
4. **Load**: Imports to SQLite with proper indexes
5. **Create Views**: Pre-computed summaries for fast queries

### Column Normalization Examples

| Original (varies by year) | Normalized |
|--------------------------|------------|
| DRUGNAME, drugname, drug_name | `drug_name` |
| PRIMARYID, primaryid | `primary_id` |
| PT, pt (Medical Dictionary term) | `reaction_term` |
| AGE, age | `patient_age` |

## Data Coverage

- **Source**: FDA FAERS (Adverse Event Reporting System)
- **Quarters Included**: 2024 Q1-Q3 (configurable)
- **Estimated Records**: ~5 million adverse event reports
- **Update Frequency**: Quarterly (matches FDA releases)

## Project Structure

```
missions/fda_api/
├── MISSION.md          # Mission specification
├── README.md           # This file
├── Dockerfile          # Container build
├── docker-compose.yml  # Orchestration
├── pipeline/
│   └── ingest.py       # Data ingestion pipeline
├── api/
│   └── main.py         # FastAPI application
└── data/               # Downloaded/processed data
    ├── raw/            # Original ZIP files
    ├── processed/      # Extracted CSVs
    └── faers.db        # SQLite database
```

## License

The underlying FDA data is in the public domain. This API wrapper is also released as public domain.

---

*Built by Gimil FDE — Turning government chaos into developer order.*
