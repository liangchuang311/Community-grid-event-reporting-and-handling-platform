from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import (
    User, EventReport, DispatchTask, DisposalRecord, EventStatus, UserRole
)
from app.schemas.schemas import (
    DisposalRecordCreate, DisposalRecordResponse
)
from app.auth import get_current_user, get_current_user_with_roles
from app.services.mock_services import sms_service

router = APIRouter(prefix="/api/disposal", tags=["处置管理"])


@router.post("/submit", response_model=DisposalRecordResponse)
def submit_disposal(
    disposal_data: DisposalRecordCreate,
    current_user: User = Depends(get_current_user_with_roles([UserRole.DISPOSAL])),
    db: Session = Depends(get_db)
):
    event = db.query(EventReport).filter(EventReport.id == disposal_data.event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="事件不存在")
    
    dispatch = db.query(DispatchTask).filter(
        DispatchTask.event_id == disposal_data.event_id,
        DispatchTask.disposal_id == current_user.id
    ).first()
    if not dispatch:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权处置此事件")
    
    if not dispatch.received_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请先接收任务")
    
    if event.status not in [EventStatus.PROCESSING, EventStatus.RETURNED]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="事件状态不正确")
    
    disposal_record = DisposalRecord(
        event_id=disposal_data.event_id,
        disposal_id=current_user.id,
        description=disposal_data.description,
        before_photo_url=disposal_data.before_photo_url,
        after_photo_url=disposal_data.after_photo_url
    )
    
    dispatch.completed_at = datetime.utcnow()
    event.status = EventStatus.REVIEWING
    event.updated_at = datetime.utcnow()
    
    db.add(disposal_record)
    db.flush()
    db.commit()
    db.refresh(disposal_record)
    
    reporter = db.query(User).filter(User.id == event.reporter_id).first()
    if reporter and reporter.phone:
        message = sms_service.generate_sms_template(
            "disposal_submitted",
            title=event.title,
            event_id=event.id
        )
        sms_service.send_sms(
            phone_number=reporter.phone,
            message=message,
            template_type="disposal_submitted",
            event_id=event.id
        )
    
    return disposal_record


@router.get("/records/{event_id}", response_model=List[DisposalRecordResponse])
def get_disposal_records(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    records = db.query(DisposalRecord).filter(
        DisposalRecord.event_id == event_id
    ).order_by(DisposalRecord.created_at.desc()).all()
    
    return records


@router.get("/my/records", response_model=List[DisposalRecordResponse])
def get_my_disposal_records(
    current_user: User = Depends(get_current_user_with_roles([UserRole.DISPOSAL])),
    db: Session = Depends(get_db)
):
    records = db.query(DisposalRecord).filter(
        DisposalRecord.disposal_id == current_user.id
    ).order_by(DisposalRecord.created_at.desc()).all()
    
    return records
