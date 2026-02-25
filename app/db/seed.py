from sqlalchemy.orm import Session
from app.models.user import User
import hashlib


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


SEED_USERS = [
    {"username": "dispatcher1", "role": "dispatcher", "password": "dispatcher123"},
    {"username": "dispatcher2", "role": "dispatcher", "password": "dispatcher123"},
    {"username": "master1", "role": "master", "password": "master123"},
    {"username": "master2", "role": "master", "password": "master123"},
]


def seed_users(db: Session) -> None:
    for user_data in SEED_USERS:
        existing = db.query(User).filter(User.username == user_data["username"]).first()
        if not existing:
            user = User(
                username=user_data["username"],
                role=user_data["role"],
                hashed_password=hash_password(user_data["password"]),
            )
            db.add(user)
    db.commit()