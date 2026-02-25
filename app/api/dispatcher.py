from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_dispatcher
from app.db.session import get_db
from app.models.request import RepairRequest, RequestStatus
from app.models.user import User
from app.schemas.request import AssignMasterRequest, RepairRequestCreate, RepairRequestRead

router = APIRouter(prefix="/dispatcher", tags=["dispatcher"])


@router.post("/requests", response_model=RepairRequestRead, status_code=status.HTTP_201_CREATED)
def create_request(
    payload: RepairRequestCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_dispatcher),
):
    """Create a new repair request with status=new."""
    req = RepairRequest(**payload.model_dump(), status=RequestStatus.new)
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@router.get("/requests", response_model=List[RepairRequestRead])
def list_requests(
    status_filter: Optional[RequestStatus] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(require_dispatcher),
):
    """List all requests, optionally filtered by status."""
    query = db.query(RepairRequest)
    if status_filter:
        query = query.filter(RepairRequest.status == status_filter)
    return query.order_by(RepairRequest.created_at.desc()).all()


@router.patch("/requests/{request_id}/assign", response_model=RepairRequestRead)
def assign_master(
    request_id: int,
    payload: AssignMasterRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_dispatcher),
):
    """Assign a master to a request (status → assigned)."""
    req = db.query(RepairRequest).filter(RepairRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    if req.status not in (RequestStatus.new, RequestStatus.assigned):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot assign: current status is '{req.status}'",
        )
    master = db.query(User).filter(User.id == payload.master_id, User.role == "master").first()
    if not master:
        raise HTTPException(status_code=404, detail="Master not found")

    req.status = RequestStatus.assigned
    req.assigned_to = payload.master_id
    db.commit()
    db.refresh(req)
    return req


@router.patch("/requests/{request_id}/cancel", response_model=RepairRequestRead)
def cancel_request(
    request_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_dispatcher),
):
    """Cancel a request (allowed from new or assigned)."""
    req = db.query(RepairRequest).filter(RepairRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    if req.status in (RequestStatus.done, RequestStatus.canceled):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot cancel: current status is '{req.status}'",
        )

    req.status = RequestStatus.canceled
    db.commit()
    db.refresh(req)
    return req
