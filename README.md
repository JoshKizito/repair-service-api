# Repair Service Requests API

A production-ready REST API for managing repair service requests with role-based access control.

## Tech Stack

- **Python 3.12** + **FastAPI** — async-capable, OpenAPI autodocs
- **SQLAlchemy 2.x** — ORM with transactional conditional updates
- **SQLite** — zero-dependency database (swap to Postgres by changing `DATABASE_URL`)
- **Docker Compose** — one-command deployment
- **Pytest** — unit + concurrency tests

## Roles & Credentials (seeded on startup)

| Username      | Role        | Password       |
|---------------|-------------|----------------|
| dispatcher1   | dispatcher  | dispatcher123  |
| dispatcher2   | dispatcher  | dispatcher123  |
| master1       | master      | master123      |
| master2       | master      | master123      |

## Quick Start

### With Docker Compose
```bash
docker compose up --build
```

API available at: http://localhost:8000  
Swagger UI: http://localhost:8000/docs

### Local Development
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Running Tests
```bash
pip install -r requirements.txt
pytest tests/ -v
```

## API Endpoints

### Auth
| Method | Path          | Description          |
|--------|---------------|----------------------|
| POST   | /auth/token   | Get JWT token        |

### Dispatcher
| Method | Path                                      | Description              |
|--------|-------------------------------------------|--------------------------|
| POST   | /dispatcher/requests                      | Create request           |
| GET    | /dispatcher/requests?status={status}      | List / filter requests   |
| PATCH  | /dispatcher/requests/{id}/assign          | Assign master            |
| PATCH  | /dispatcher/requests/{id}/cancel          | Cancel request           |

### Master
| Method | Path                                      | Description              |
|--------|-------------------------------------------|--------------------------|
| GET    | /master/requests                          | List assigned requests   |
| PATCH  | /master/requests/{id}/take                | Take to work (→ in_progress) |
| PATCH  | /master/requests/{id}/complete            | Complete (→ done)        |

## Status Flow

```
new → assigned → in_progress → done
 ↓        ↓           ↓
canceled canceled    canceled (not allowed from in_progress+)
```

## Concurrency Strategy

The "take to work" endpoint uses a **conditional atomic UPDATE**:

```sql
UPDATE repair_requests
SET status = 'in_progress'
WHERE id = :id
  AND status = 'assigned'
  AND assigned_to = :master_id
```

If `rowcount == 0`, the record was already mutated by a concurrent request → HTTP 409 Conflict is returned. No application-level locking, no SELECT-then-UPDATE race window.

## Environment Variables

| Variable                    | Default                        | Description           |
|-----------------------------|--------------------------------|-----------------------|
| DATABASE_URL                | sqlite:///./repair_service.db  | SQLAlchemy DSN        |
| SECRET_KEY                  | (insecure default)             | JWT signing key       |
| ACCESS_TOKEN_EXPIRE_MINUTES | 60                             | Token TTL in minutes  |
