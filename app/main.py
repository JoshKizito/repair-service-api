from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import auth, dispatcher, master
from app.db.seed import seed_users
from app.db.session import Base, SessionLocal, engine
from app.models import request, user  # noqa: F401 — ensure models are registered


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_users(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Repair Service Requests API",
    description="Manage repair service requests with role-based access control.",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API ROUTERS ───────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(dispatcher.router)
app.include_router(master.router)


# ── HEALTH ────────────────────────────────────────────────────────────
@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}


# ── SERVE FRONTEND ────────────────────────────────────────────────────
_frontend_dir = Path(__file__).parent.parent / "frontend"
if _frontend_dir.exists():
    app.mount("/ui", StaticFiles(directory=str(_frontend_dir), html=True), name="frontend")

    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(str(_frontend_dir / "index.html"))
