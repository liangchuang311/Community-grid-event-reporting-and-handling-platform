from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import (
    User, EventReport, DispatchTask, GridArea, EventStatus, UserRole
)
from app.schemas.schemas import (
    DispatchTaskCreate, DispatchTaskResponse,
    EventReportResponse
)
from app.auth import get_current_user, get_current_user_with_roles
from app.services.mock_services import sms_service

router = APIRouter(prefix="/api/dispatches", tags=["分派管理"])


def get_dispatch_with_details(dispatch: DispatchTask, db: Session) -> DispatchTaskResponse:
    disposal = db.query(User).filter(User.id == dispatch.disposal_id).first()
    
    event = db.query(EventReport).filter(EventReport.id == dispatch.event_id).first()
    event_response = None
    if event:
        reporter = db.query(User).filter(User.id == event.reporter_id).first()
        grid = db.query(GridArea).filter(GridArea.id == event.grid_id).first()
        event_response = EventReportResponse(
            id=event.id,
            title=event.title,
            description=event.description,
            category=event.category,
            location_text=event.location_text,
            location_lat=event.location_lat,
            location_lng=event.location_lng,
            grid_id=event.grid_id,
            status=event.status,
            reporter_id=event.reporter_id,
            reporter_name=reporter.real_name if reporter else None,
            grid_name=grid.name if grid else None,
            created_at=event.created_at,
            updated_at=event.updated_at,
            attachments=event.attachments
        )
    
    response = DispatchTaskResponse(
        id=dispatch.id,
        event_id=dispatch.event_id,
        dispatcher_id=dispatch.dispatcher_id,
        disposal_id=dispatch.disposal_id,
        disposal_name=disposal.real_name if disposal else None,
        instructions=dispatch.instructions,
        priority=dispatch.priority,
        received_at=dispatch.received_at,
        completed_at=dispatch.completed_at,
        created_at=dispatch.created_at,
        updated_at=dispatch.updated_at,
        event=event_response
    )
    return response


@router.post("/", response_model=DispatchTaskResponse)
def dispatch_event(
    dispatch_data: DispatchTaskCreate,
    current_user: User = Depends(get_current_user_with_roles([UserRole.DISPATCHER])),
    db: Session = Depends(get_db)
):
    event = db.query(EventReport).filter(EventReport.id == dispatch_data.event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="事件不存在")
    
    if event.status != EventStatus.REPORTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该事件已被分派")
    
    disposal = db.query(User).filter(
        User.id == dispatch_data.disposal_id,
        User.role == UserRole.DISPOSAL
    ).first()
    if not disposal:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="处置人员不存在")
    
    dispatch = DispatchTask(
        event_id=dispatch_data.event_id,
        dispatcher_id=current_user.id,
        disposal_id=dispatch_data.disposal_id,
        instructions=dispatch_data.instructions,
        priority=dispatch_data.priority
    )
    
    event.status = EventStatus.DISPATCHED
    event.updated_at = datetime.utcnow()
    
    db.add(dispatch)
    db.flush()
    db.commit()
    db.refresh(dispatch)
    
    priority_label = "一般" if dispatch_data.priority == 1 else "紧急" if dispatch_data.priority == 2 else "非常紧急"
    
    if disposal.phone:
        message = sms_service.generate_sms_template(
            "task_received",
            title=event.title,
            priority=priority_label
        )
        sms_service.send_sms(
            phone_number=disposal.phone,
            message=message,
            template_type="task_received",
            event_id=event.id
        )
    
    reporter = db.query(User).filter(User.id == event.reporter_id).first()
    if reporter and reporter.phone:
        message = sms_service.generate_sms_template(
            "event_dispatched",
            title=event.title,
            disposal_name=disposal.real_name
        )
        sms_service.send_sms(
            phone_number=reporter.phone,
            message=message,
            template_type="event_dispatched",
            event_id=event.id
        )
    
    return get_dispatch_with_details(dispatch, db)


@router.get("/pending", response_model=List[DispatchTaskResponse])
def get_pending_dispatches(
    current_user: User = Depends(get_current_user_with_roles([UserRole.DISPATCHER])),
    db: Session = Depends(get_db)
):
    dispatches = db.query(DispatchTask).filter(
        DispatchTask.received_at == None
    ).order_by(DispatchTask.created_at.desc()).all()
    
    return [get_dispatch_with_details(d, db) for d in dispatches]


@router.get("/my", response_model=List[DispatchTaskResponse])
def get_my_dispatches(
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user_with_roles([UserRole.DISPOSAL])),
    db: Session = Depends(get_db)
):
    query = db.query(DispatchTask).filter(DispatchTask.disposal_id == current_user.id)
    
    if status == "pending":
        query = query.filter(DispatchTask.received_at == None)
    elif status == "active":
        query = query.filter(
            DispatchTask.received_at != None,
            DispatchTask.completed_at == None
        )
    elif status == "completed":
        query = query.filter(DispatchTask.completed_at != None)
    
    dispatches = query.order_by(DispatchTask.created_at.desc()).all()
    
    return [get_dispatch_with_details(d, db) for d in dispatches]


@router.post("/{dispatch_id}/receive", response_model=DispatchTaskResponse)
def receive_task(
    dispatch_id: int,
    current_user: User = Depends(get_current_user_with_roles([UserRole.DISPOSAL])),
    db: Session = Depends(get_db)
):
    dispatch = db.query(DispatchTask).filter(DispatchTask.id == dispatch_id).first()
    if not dispatch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="分派任务不存在")
    
    if dispatch.disposal_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权接收此任务")
    
    if dispatch.received_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="任务已被接收")
    
    dispatch.received_at = datetime.utcnow()
    
    event = db.query(EventReport).filter(EventReport.id == dispatch.event_id).first()
    if event:
        event.status = EventStatus.PROCESSING
        event.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(dispatch)
    
    return get_dispatch_with_details(dispatch, db)


@router.get("/{dispatch_id}", response_model=DispatchTaskResponse)
def get_dispatch_detail(
    dispatch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    dispatch = db.query(DispatchTask).filter(DispatchTask.id == dispatch_id).first()
    if not dispatch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="分派任务不存在")
    
    return get_dispatch_with_details(dispatch, db)
