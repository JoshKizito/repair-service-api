from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.request import RequestStatus


class RepairRequestCreate(BaseModel):
    client_name: str = Field(..., min_length=1, max_length=128)
    phone: str = Field(..., min_length=1, max_length=32)
    address: str = Field(..., min_length=1, max_length=256)
    problem_text: str = Field(..., min_length=1)


class RepairRequestRead(BaseModel):
    id: int
    client_name: str
    phone: str
    address: str
    problem_text: str
    status: RequestStatus
    assigned_to: Optional[int]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssignMasterRequest(BaseModel):
    master_id: int
