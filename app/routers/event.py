from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.db.session import get_db
from app.db.models import (
    User, EventReport, EventAttachment, GridArea, EventStatus
)
from app.schemas.schemas import (
    EventReportCreate, EventReportResponse, 
    SimilarEventResponse, SimilarEvent
)
from app.auth import get_current_user
from app.services.mock_services import sms_service, voice_service

router = APIRouter(prefix="/api/events", tags=["事件管理"])


def get_event_with_details(event: EventReport, db: Session) -> EventReportResponse:
    reporter = db.query(User).filter(User.id == event.reporter_id).first()
    grid = db.query(GridArea).filter(GridArea.id == event.grid_id).first()
    
    response = EventReportResponse(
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
    return response


@router.post("/", response_model=EventReportResponse)
def create_event(
    event_data: EventReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    grid = db.query(GridArea).filter(GridArea.id == event_data.grid_id).first()
    if not grid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="网格不存在")
    
    event = EventReport(
        title=event_data.title,
        description=event_data.description,
        category=event_data.category,
        location_text=event_data.location_text,
        location_lat=event_data.location_lat,
        location_lng=event_data.location_lng,
        grid_id=event_data.grid_id,
        reporter_id=current_user.id,
        status=EventStatus.REPORTED
    )
    db.add(event)
    db.flush()
    
    for attach_data in event_data.attachments:
        attachment = EventAttachment(
            event_id=event.id,
            attachment_type=attach_data.attachment_type,
            url=attach_data.url,
            description=attach_data.description
        )
        db.add(attachment)
    
    db.commit()
    db.refresh(event)
    
    if current_user.phone:
        message = sms_service.generate_sms_template(
            "event_reported",
            title=event.title,
            event_id=event.id
        )
        sms_service.send_sms(
            phone_number=current_user.phone,
            message=message,
            template_type="event_reported",
            event_id=event.id
        )
    
    return get_event_with_details(event, db)


@router.get("/similar", response_model=SimilarEventResponse)
def check_similar_events(
    grid_id: int,
    category: str,
    title: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    title_keywords = [kw for kw in title.replace(" ", "") if len(kw) > 0]
    if not title_keywords:
        return SimilarEventResponse(
            has_similar=False,
            similar_events=[],
            message="没有找到相似事件"
        )
    
    similar_events = db.query(EventReport).filter(
        EventReport.grid_id == grid_id,
        EventReport.category == category,
        EventReport.status.in_([EventStatus.REPORTED, EventStatus.DISPATCHED, EventStatus.PROCESSING]),
        or_(*[EventReport.title.ilike(f"%{kw}%") for kw in title_keywords[:3]])
    ).limit(5).all()
    
    similar_list = [
        SimilarEvent(
            id=e.id,
            title=e.title,
            category=e.category,
            status=e.status,
            created_at=e.created_at
        ) for e in similar_events
    ]
    
    return SimilarEventResponse(
        has_similar=len(similar_list) > 0,
        similar_events=similar_list,
        message=f"找到 {len(similar_list)} 个相似事件" if similar_list else "没有找到相似事件"
    )


@router.get("/my", response_model=List[EventReportResponse])
def get_my_events(
    status: Optional[str] = Query(None, description="按状态过滤"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(EventReport).filter(EventReport.reporter_id == current_user.id)
    
    if status:
        query = query.filter(EventReport.status == status)
    
    events = query.order_by(EventReport.created_at.desc()).all()
    
    return [get_event_with_details(e, db) for e in events]


@router.get("/{event_id}", response_model=EventReportResponse)
def get_event_detail(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event = db.query(EventReport).filter(EventReport.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="事件不存在")
    
    return get_event_with_details(event, db)


@router.get("/", response_model=List[EventReportResponse])
def get_all_events(
    status: Optional[str] = Query(None),
    grid_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(EventReport)
    
    if status:
        query = query.filter(EventReport.status == status)
    if grid_id:
        query = query.filter(EventReport.grid_id == grid_id)
    
    events = query.order_by(EventReport.created_at.desc()).all()
    
    return [get_event_with_details(e, db) for e in events]
