import enum
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text, func

from app.db.session import Base


class RequestStatus(str, enum.Enum):
    new = "new"
    assigned = "assigned"
    in_progress = "in_progress"
    done = "done"
    canceled = "canceled"


class RepairRequest(Base):
    __tablename__ = "repair_requests"

    id = Column(Integer, primary_key=True, index=True)
    client_name = Column(String(128), nullable=False)
    phone = Column(String(32), nullable=False)
    address = Column(String(256), nullable=False)
    problem_text = Column(Text, nullable=False)
    status = Column(
        Enum(RequestStatus),
        nullable=False,
        default=RequestStatus.new,
        index=True,
    )
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
