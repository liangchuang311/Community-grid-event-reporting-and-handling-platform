from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.session import get_db
from app.db.models import User, EventReport, EventStatus, EventCategory, UserRole
from app.schemas.schemas import StatisticsResponse, StatisticsByCategory, StatisticsByStatus
from app.auth import get_current_user

router = APIRouter(prefix="/api/stats", tags=["统计分析"])


@router.get("/summary", response_model=StatisticsResponse)
def get_statistics(
    grid_id: int = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    base_query = db.query(EventReport)
    
    if grid_id:
        base_query = base_query.filter(EventReport.grid_id == grid_id)
    
    total_events = base_query.count()
    
    today_reported = base_query.filter(
        EventReport.created_at >= today_start,
        EventReport.created_at <= today_end
    ).count()
    
    today_closed = base_query.filter(
        EventReport.status == EventStatus.CLOSED,
        EventReport.updated_at >= today_start,
        EventReport.updated_at <= today_end
    ).count()
    
    category_stats = db.query(
        EventReport.category,
        func.count(EventReport.id).label('count')
    )
    
    if grid_id:
        category_stats = category_stats.filter(EventReport.grid_id == grid_id)
    
    category_stats = category_stats.group_by(EventReport.category).all()
    
    by_category = []
    for cat, count in category_stats:
        if isinstance(cat, EventCategory):
            by_category.append(StatisticsByCategory(category=cat.value, count=count))
        else:
            by_category.append(StatisticsByCategory(category=str(cat), count=count))
    
    status_stats = db.query(
        EventReport.status,
        func.count(EventReport.id).label('count')
    )
    
    if grid_id:
        status_stats = status_stats.filter(EventReport.grid_id == grid_id)
    
    status_stats = status_stats.group_by(EventReport.status).all()
    
    by_status = []
    for status, count in status_stats:
        if isinstance(status, EventStatus):
            by_status.append(StatisticsByStatus(status=status.value, count=count))
        else:
            by_status.append(StatisticsByStatus(status=str(status), count=count))
    
    return StatisticsResponse(
        total_events=total_events,
        by_category=by_category,
        by_status=by_status,
        today_reported=today_reported,
        today_closed=today_closed
    )
