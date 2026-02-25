# PROMPTS.md — AI Prompt Templates for Repair Service API

This file documents the prompts used to generate, extend, and maintain this project.

---

## Prompt 1: Initial Project Generation

```
You are a senior backend architect and DevOps engineer.
Generate a complete production-ready FastAPI project for a web service called "Repair Service Requests".

Technical stack: Python, FastAPI, SQLAlchemy, SQLite, Docker Compose, Pytest.

Requirements:
- Roles: dispatcher, master (simple auth via seeded users)
- Request entity: clientName, phone, address, problemText, status (new|assigned|in_progress|done|canceled), assignedTo, createdAt, updatedAt
- Endpoints: create request, dispatcher CRUD+filter+assign+cancel, master list/take/complete
- CRITICAL: Safe race condition handling for concurrent "take to work" — use conditional UPDATE logic
- Provide: clean modular structure, Dockerfile, docker-compose.yml, seed data, 2 automated tests (including concurrency), README.md, DECISIONS.md, PROMPTS.md
```

---

## Prompt 2: Add a New Endpoint

```
Add a GET /requests/{id} endpoint accessible to both roles.
Follow the existing pattern: add to the appropriate router,
use the RepairRequestRead schema, and add a test in test_workflow.py.
```

---

## Prompt 3: Migrate from SQLite to PostgreSQL

```
Modify the project to support PostgreSQL as the primary database.
1. Update docker-compose.yml to add a postgres service.
2. Update DATABASE_URL in the environment.
3. Replace SQLite connect_args with PostgreSQL-compatible settings.
4. Update the conditional UPDATE in take_to_work to use SELECT FOR UPDATE SKIP LOCKED
   as an alternative concurrency strategy suitable for Postgres.
5. Add alembic for database migrations.
```

---

## Prompt 4: Add Request History / Audit Log

```
Add an audit log feature:
- New AuditLog model: request_id, changed_by (user_id), old_status, new_status, changed_at
- Log every status change in a separate table
- Expose GET /dispatcher/requests/{id}/history endpoint
- Write a test that verifies audit entries are created during the workflow
```

---

## Prompt 5: Add Pagination to List Endpoints

```
Add cursor-based or offset pagination to:
- GET /dispatcher/requests
- GET /master/requests

Use query parameters: skip (default 0) and limit (default 20, max 100).
Return a PaginatedResponse schema with items, total, skip, limit fields.
Update the existing tests to account for paginated responses.
```

---

## Prompt 6: Extend Tests for Edge Cases

```
Add the following test cases to test_workflow.py:
- Assigning a non-existent master returns 404
- Assigning to a user with role=dispatcher returns 404
- Master cannot complete a request that belongs to a different master
- Creating a request with missing required fields returns 422
- Dispatcher cannot take a request to work (403)
```

---

## Prompt 7: Production Hardening Checklist

```
Review this FastAPI project and suggest production hardening improvements:
1. Rate limiting (slowapi or nginx)
2. Request ID middleware for distributed tracing
3. Structured JSON logging (structlog or python-json-logger)
4. Alembic migration setup
5. Secrets management (replace hardcoded SECRET_KEY)
6. CORS configuration
7. Input sanitization and max body size

Implement items 3 (structured logging) and 6 (CORS) directly in the code.
```
