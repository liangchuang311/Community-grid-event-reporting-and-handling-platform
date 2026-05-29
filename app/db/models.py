from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, Index
from sqlalchemy.orm import relationship, declarative_base
import enum

Base = declarative_base()


class UserRole(str, enum.Enum):
    REPORTER = "reporter"
    DISPATCHER = "dispatcher"
    DISPOSAL = "disposal"
    AUDITOR = "auditor"


class EventStatus(str, enum.Enum):
    REPORTED = "reported"
    DISPATCHED = "dispatched"
    PROCESSING = "processing"
    REVIEWING = "reviewing"
    RETURNED = "returned"
    CLOSED = "closed"


class EventCategory(str, enum.Enum):
    INFRASTRUCTURE = "infrastructure"
    ENVIRONMENT = "environment"
    SECURITY = "security"
    SERVICE = "service"
    OTHER = "other"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    real_name = Column(String(50), nullable=False)
    phone = Column(String(20))
    role = Column(Enum(UserRole), nullable=False)
    grid_id = Column(Integer, ForeignKey("grid_areas.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    grid_area = relationship("GridArea", back_populates="users")
    events_reported = relationship("EventReport", foreign_keys="EventReport.reporter_id", back_populates="reporter")
    dispatches_received = relationship("DispatchTask", foreign_keys="DispatchTask.disposal_id", back_populates="disposal_person")
    dispatches_created = relationship("DispatchTask", foreign_keys="DispatchTask.dispatcher_id", back_populates="dispatcher")
    audits = relationship("AuditLog", back_populates="auditor")


class GridArea(Base):
    __tablename__ = "grid_areas"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), unique=True, index=True, nullable=False)
    description = Column(Text)
    parent_id = Column(Integer, ForeignKey("grid_areas.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="grid_area")
    events = relationship("EventReport", back_populates="grid_area")
    children = relationship("GridArea")


class EventReport(Base):
    __tablename__ = "event_reports"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    category = Column(Enum(EventCategory), nullable=False)
    location_text = Column(String(200))
    location_lat = Column(String(50))
    location_lng = Column(String(50))
    status = Column(Enum(EventStatus), default=EventStatus.REPORTED, nullable=False)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    grid_id = Column(Integer, ForeignKey("grid_areas.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    reporter = relationship("User", back_populates="events_reported")
    grid_area = relationship("GridArea", back_populates="events")
    attachments = relationship("EventAttachment", back_populates="event", cascade="all, delete-orphan")
    dispatches = relationship("DispatchTask", back_populates="event", cascade="all, delete-orphan")
    disposal_records = relationship("DisposalRecord", back_populates="event", cascade="all, delete-orphan")

    __table_args__ = (
        Index('ix_events_grid_category', 'grid_id', 'category'),
        Index('ix_events_status_created', 'status', 'created_at'),
    )


class EventAttachment(Base):
    __tablename__ = "event_attachments"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("event_reports.id"), nullable=False)
    attachment_type = Column(String(50), default="image")
    url = Column(String(500), nullable=False)
    description = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)

    event = relationship("EventReport", back_populates="attachments")


class DispatchTask(Base):
    __tablename__ = "dispatch_tasks"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("event_reports.id"), nullable=False)
    dispatcher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    disposal_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    instructions = Column(Text)
    priority = Column(Integer, default=1)
    deadline = Column(DateTime)
    received_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    event = relationship("EventReport", back_populates="dispatches")
    dispatcher = relationship("User", foreign_keys=[dispatcher_id], back_populates="dispatches_created")
    disposal_person = relationship("User", foreign_keys=[disposal_id], back_populates="dispatches_received")


class DisposalRecord(Base):
    __tablename__ = "disposal_records"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("event_reports.id"), nullable=False)
    disposal_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    description = Column(Text)
    before_photo_url = Column(String(500))
    after_photo_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

    event = relationship("EventReport", back_populates="disposal_records")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("event_reports.id"), nullable=False)
    auditor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(50), nullable=False)
    comment = Column(Text)
    previous_status = Column(Enum(EventStatus))
    new_status = Column(Enum(EventStatus))
    created_at = Column(DateTime, default=datetime.utcnow)

    auditor = relationship("User", back_populates="audits")
