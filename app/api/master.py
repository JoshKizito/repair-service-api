from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.api.deps import require_master
from app.db.session import get_db
from app.models.request import RepairRequest, RequestStatus
from app.models.user import User
from app.schemas.request import RepairRequestRead

router = APIRouter(prefix="/master", tags=["master"])


@router.get("/requests", response_model=List[RepairRequestRead])
def list_assigned_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_master),
):
    """List all requests assigned to the current master."""
    return (
        db.query(RepairRequest)
        .filter(
            RepairRequest.assigned_to == current_user.id,
            RepairRequest.status.in_([RequestStatus.assigned, RequestStatus.in_progress]),
        )
        .order_by(RepairRequest.created_at.desc())
        .all()
    )


@router.patch("/requests/{request_id}/take", response_model=RepairRequestRead)
def take_to_work(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_master),
):
    """
    Take a request to work (assigned → in_progress).

    RACE CONDITION SAFETY:
    Uses a conditional UPDATE with WHERE clause checking both id AND current status.
    SQLAlchemy's update() with synchronize_session=False issues a single atomic SQL UPDATE:

        UPDATE repair_requests
        SET status = 'in_progress', updated_at = now()
        WHERE id = :id
          AND status = 'assigned'
          AND assigned_to = :master_id

    rowcount == 0 means another concurrent request already changed the status,
    so we return HTTP 409 Conflict. This is safe under SQLite's serialized writes
    and scales to Postgres with READ COMMITTED isolation.
    """
    rows_updated = (
        db.query(RepairRequest)
        .filter(
            and_(
                RepairRequest.id == request_id,
                RepairRequest.status == RequestStatus.assigned,
                RepairRequest.assigned_to == current_user.id,
            )
        )
        .update(
            {"status": RequestStatus.in_progress},
            synchronize_session=False,
        )
    )
    db.commit()

    if rows_updated == 0:
        # Either not found, not assigned to this master, or already taken by a concurrent request
        req = db.query(RepairRequest).filter(RepairRequest.id == request_id).first()
        if not req:
            raise HTTPException(status_code=404, detail="Request not found")
        if req.assigned_to != current_user.id:
            raise HTTPException(status_code=403, detail="This request is not assigned to you")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Request is already in status '{req.status}'. Concurrent take detected.",
        )

    db.expire_all()
    req = db.query(RepairRequest).filter(RepairRequest.id == request_id).first()
    return req


@router.patch("/requests/{request_id}/complete", response_model=RepairRequestRead)
def complete_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_master),
):
    """Complete a request (in_progress → done)."""
    rows_updated = (
        db.query(RepairRequest)
        .filter(
            and_(
                RepairRequest.id == request_id,
                RepairRequest.status == RequestStatus.in_progress,
                RepairRequest.assigned_to == current_user.id,
            )
        )
        .update(
            {"status": RequestStatus.done},
            synchronize_session=False,
        )
    )
    db.commit()

    if rows_updated == 0:
        req = db.query(RepairRequest).filter(RepairRequest.id == request_id).first()
        if not req:
            raise HTTPException(status_code=404, detail="Request not found")
        if req.assigned_to != current_user.id:
            raise HTTPException(status_code=403, detail="This request is not assigned to you")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Request is not in_progress (current: '{req.status}')",
        )

    db.expire_all()
    req = db.query(RepairRequest).filter(RepairRequest.id == request_id).first()
    return req
