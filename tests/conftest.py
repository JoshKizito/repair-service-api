import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base, get_db
from app.db.seed import seed_users
from app.main import app

TEST_DATABASE_URL = "sqlite:///./test_repair_service.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_users(db)
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="session")
def client():
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def dispatcher_token(client):
    resp = client.post("/auth/token", json={"username": "dispatcher1", "password": "dispatcher123"})
    return resp.json()["access_token"]


@pytest.fixture(scope="session")
def master_token(client):
    resp = client.post("/auth/token", json={"username": "master1", "password": "master123"})
    return resp.json()["access_token"]


@pytest.fixture
def dispatcher_headers(dispatcher_token):
    return {"Authorization": f"Bearer {dispatcher_token}"}


@pytest.fixture
def master_headers(master_token):
    return {"Authorization": f"Bearer {master_token}"}
