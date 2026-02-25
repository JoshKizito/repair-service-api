# Architecture Decision Records (ADR)

## ADR-001: SQLite as the default database

**Decision:** Use SQLite with SQLAlchemy, with `DATABASE_URL` configurable via environment variable.

**Rationale:** SQLite requires zero infrastructure, making the project runnable with a single `docker compose up`. The conditional UPDATE concurrency strategy works correctly with SQLite because SQLite serializes writes at the database level. Migrating to PostgreSQL or MySQL requires only changing `DATABASE_URL` — no code changes needed. SQLAlchemy abstracts the dialect.

**Trade-offs:** SQLite does not support concurrent writes from multiple processes. For multi-process deployments, set `DATABASE_URL` to a Postgres DSN.

---

## ADR-002: Conditional UPDATE for race condition prevention (no application locks)

**Decision:** Use `UPDATE ... WHERE id = :id AND status = 'assigned'` and check `rowcount`.

**Rationale:** The naive approach — SELECT, check status, UPDATE — has a TOCTOU (Time-Of-Check/Time-Of-Use) race window. Two threads can both read `status=assigned`, both pass the check, and both update. The conditional UPDATE is a single atomic SQL statement: the database engine guarantees that only one concurrent write can match the WHERE predicate. `rowcount == 0` is the definitive signal that a concurrent transaction won the race. This is the standard pattern used in optimistic concurrency control.

**Trade-offs:** Requires the application to do a second SELECT to determine the correct error message (not found vs. wrong status vs. race). This is an acceptable cost compared to pessimistic locking (`SELECT FOR UPDATE`), which can cause deadlocks and is not supported by SQLite.

---

## ADR-003: JWT Bearer tokens for authentication (no sessions)

**Decision:** Issue signed JWT tokens at `/auth/token`; validate on every request via the `Authorization: Bearer` header.

**Rationale:** Stateless authentication fits a REST API and scales horizontally without a shared session store. Roles are embedded in the token payload, eliminating per-request DB lookups for authorization. Python-jose handles token signing/verification.

**Trade-offs:** Tokens cannot be invalidated before expiry without a blocklist (not implemented for simplicity). For production, either keep TTL short (done: 60 min) or add a Redis-backed blocklist.

---

## ADR-004: Role enforcement via FastAPI dependency injection

**Decision:** `require_dispatcher` and `require_master` are FastAPI `Depends` functions injected into route handlers.

**Rationale:** Dependency injection keeps route handlers focused on business logic. Role checks are declared at the function signature level, making them immediately visible and easy to audit. Adding a new role requires creating one new dependency function.

**Trade-offs:** None significant for this scale. For fine-grained permissions (e.g., dispatcher can only cancel their own requests) consider a permission-based system like Casbin.

---

## ADR-005: Modular project structure (api / models / schemas / services)

**Decision:** Separate packages for API routes, SQLAlchemy models, Pydantic schemas, and core utilities.

**Rationale:** Follows FastAPI best practices for maintainable projects. Each layer has a single responsibility: `models` = DB shape, `schemas` = API contract, `api` = HTTP routing. Adding a new entity requires touching each layer independently without coupling.

**Trade-offs:** More files than a single-file app. Justified once the project exceeds ~3 entities.

---

## ADR-006: Database seeded on startup via lifespan hook

**Decision:** `seed_users()` is called inside FastAPI's `lifespan` context manager after `create_all()`.

**Rationale:** Ensures the application is always in a runnable state with test credentials, regardless of whether the DB file existed. The seed function is idempotent (checks for existing usernames before inserting).

**Trade-offs:** Production deployments should disable seeding or move it to a separate migration step (e.g., Alembic). For this service, simplicity is preferred.

---

## ADR-007: Non-root Docker user and health check

**Decision:** The Dockerfile creates an `appuser` and runs the application as a non-root user. A `HEALTHCHECK` instruction pings `/health`.

**Rationale:** Running as root inside a container is a security risk — a container escape would give root on the host. The health check allows Docker Compose and orchestrators (Kubernetes, ECS) to detect unresponsive containers and restart them automatically.

**Trade-offs:** Slight increase in Dockerfile complexity. The benefit of reduced attack surface is always worth it.
