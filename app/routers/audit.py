from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import (
    User, EventReport, AuditLog, EventStatus, UserRole
)
from app.schemas.schemas import (
    AuditLogResponse, AuditCreate
)
from app.auth import get_current_user, get_current_user_with_roles
from app.services.mock_services import sms_service

router = APIRouter(prefix="/api/audit", tags=["审计复核"])


def get_audit_with_details(audit: AuditLog, db: Session) -> AuditLogResponse:
    auditor = db.query(User).filter(User.id == audit.auditor_id).first()
    
    return AuditLogResponse(
        id=audit.id,
        event_id=audit.event_id,
        auditor_id=audit.auditor_id,
        auditor_name=auditor.real_name if auditor else None,
        action=audit.action,
        comment=audit.comment,
        previous_status=audit.previous_status,
        new_status=audit.new_status,
        created_at=audit.created_at
    )


@router.post("/{event_id}/approve", response_model=AuditLogResponse)
def approve_event(
    event_id: int,
    audit_data: AuditCreate,
    current_user: User = Depends(get_current_user_with_roles([UserRole.AUDITOR])),
    db: Session = Depends(get_db)
):
    event = db.query(EventReport).filter(EventReport.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="事件不存在")
    
    if event.status != EventStatus.REVIEWING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="事件不在复核状态")
    
    previous_status = event.status
    event.status = EventStatus.CLOSED
    event.updated_at = datetime.utcnow()
    
    audit_log = AuditLog(
        event_id=event_id,
        auditor_id=current_user.id,
        action="approve",
        comment=audit_data.comment,
        previous_status=previous_status,
        new_status=EventStatus.CLOSED
    )
    
    db.add(audit_log)
    db.flush()
    db.commit()
    db.refresh(audit_log)
    
    reporter = db.query(User).filter(User.id == event.reporter_id).first()
    if reporter and reporter.phone:
        message = sms_service.generate_sms_template(
            "audit_approved",
            title=event.title,
            event_id=event.id
        )
        sms_service.send_sms(
            phone_number=reporter.phone,
            message=message,
            template_type="audit_approved",
            event_id=event.id
        )
    
    return get_audit_with_details(audit_log, db)


@router.post("/{event_id}/reject", response_model=AuditLogResponse)
def reject_event(
    event_id: int,
    audit_data: AuditCreate,
    current_user: User = Depends(get_current_user_with_roles([UserRole.AUDITOR])),
    db: Session = Depends(get_db)
):
    event = db.query(EventReport).filter(EventReport.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="事件不存在")
    
    if event.status != EventStatus.REVIEWING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="事件不在复核状态")
    
    if not audit_data.comment or not audit_data.comment.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="退回原因不能为空")
    
    previous_status = event.status
    event.status = EventStatus.RETURNED
    event.updated_at = datetime.utcnow()
    
    audit_log = AuditLog(
        event_id=event_id,
        auditor_id=current_user.id,
        action="reject",
        comment=audit_data.comment,
        previous_status=previous_status,
        new_status=EventStatus.RETURNED
    )
    
    db.add(audit_log)
    db.flush()
    db.commit()
    db.refresh(audit_log)
    
    reporter = db.query(User).filter(User.id == event.reporter_id).first()
    if reporter and reporter.phone:
        message = sms_service.generate_sms_template(
            "audit_rejected",
            title=event.title,
            reason=audit_data.comment or "处置不合格"
        )
        sms_service.send_sms(
            phone_number=reporter.phone,
            message=message,
            template_type="audit_rejected",
            event_id=event.id
        )
    
    return get_audit_with_details(audit_log, db)


@router.get("/logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    event_id: Optional[int] = None,
    current_user: User = Depends(get_current_user_with_roles([UserRole.AUDITOR])),
    db: Session = Depends(get_db)
):
    query = db.query(AuditLog)
    
    if event_id:
        query = query.filter(AuditLog.event_id == event_id)
    
    logs = query.order_by(AuditLog.created_at.desc()).all()
    
    return [get_audit_with_details(log, db) for log in logs]


@router.get("/logs/{event_id}", response_model=List[AuditLogResponse])
def get_event_audit_logs(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    logs = db.query(AuditLog).filter(
        AuditLog.event_id == event_id
    ).order_by(AuditLog.created_at.desc()).all()
    
    return [get_audit_with_details(log, db) for log in logs]


@router.get("/pending", response_model=List)
def get_pending_audit_events(
    current_user: User = Depends(get_current_user_with_roles([UserRole.AUDITOR])),
    db: Session = Depends(get_db)
):
    from app.routers.event import get_event_with_details
    
    events = db.query(EventReport).filter(
        EventReport.status == EventStatus.REVIEWING
    ).order_by(EventReport.updated_at.desc()).all()
    
    return [get_event_with_details(e, db) for e in events]
