from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from app.db.models import UserRole, EventStatus, EventCategory


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    real_name: str
    phone: Optional[str]
    role: UserRole
    grid_id: Optional[int]

    class Config:
        from_attributes = True


class GridAreaBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    parent_id: Optional[int] = None


class GridAreaCreate(GridAreaBase):
    pass


class GridAreaResponse(GridAreaBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class EventAttachmentBase(BaseModel):
    attachment_type: str = "image"
    url: str
    description: Optional[str] = None


class EventAttachmentCreate(EventAttachmentBase):
    pass


class EventAttachmentResponse(EventAttachmentBase):
    id: int
    event_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class EventReportBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    category: EventCategory
    location_text: Optional[str] = None
    location_lat: Optional[str] = None
    location_lng: Optional[str] = None
    grid_id: int


class EventReportCreate(EventReportBase):
    attachments: List[EventAttachmentCreate] = []


class EventReportResponse(EventReportBase):
    id: int
    status: EventStatus
    reporter_id: int
    reporter_name: Optional[str] = None
    grid_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    attachments: List[EventAttachmentResponse] = []

    class Config:
        from_attributes = True


class SimilarEvent(BaseModel):
    id: int
    title: str
    category: EventCategory
    status: EventStatus
    created_at: datetime


class SimilarEventResponse(BaseModel):
    has_similar: bool
    similar_events: List[SimilarEvent]
    message: str


class DispatchTaskBase(BaseModel):
    instructions: Optional[str] = None
    priority: int = 1


class DispatchTaskCreate(DispatchTaskBase):
    event_id: int
    disposal_id: int


class DispatchTaskResponse(DispatchTaskBase):
    id: int
    event_id: int
    dispatcher_id: int
    disposal_id: int
    disposal_name: Optional[str] = None
    received_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    event: Optional[EventReportResponse] = None

    class Config:
        from_attributes = True


class DisposalRecordBase(BaseModel):
    description: str
    before_photo_url: Optional[str] = None
    after_photo_url: Optional[str] = None


class DisposalRecordCreate(DisposalRecordBase):
    event_id: int


class DisposalRecordResponse(DisposalRecordBase):
    id: int
    event_id: int
    disposal_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class AuditLogBase(BaseModel):
    action: str
    comment: Optional[str] = None


class AuditLogResponse(AuditLogBase):
    id: int
    event_id: int
    auditor_id: int
    auditor_name: Optional[str] = None
    previous_status: Optional[EventStatus] = None
    new_status: Optional[EventStatus] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AuditCreate(BaseModel):
    comment: Optional[str] = None


class StatisticsByCategory(BaseModel):
    category: str
    count: int


class StatisticsByStatus(BaseModel):
    status: str
    count: int


class StatisticsResponse(BaseModel):
    total_events: int
    by_category: List[StatisticsByCategory]
    by_status: List[StatisticsByStatus]
    today_reported: int
    today_closed: int


class VoiceNoteBase(BaseModel):
    duration_seconds: int = 0
    note_type: str = "report"
    title: Optional[str] = None


class VoiceNoteCreate(VoiceNoteBase):
    event_id: int
    auto_transcribe: bool = True


class VoiceNoteResponse(VoiceNoteBase):
    id: int
    note_id: str
    audio_url: str
    event_id: int
    user_id: int
    user_name: Optional[str] = None
    transcription: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class VoiceNoteTranscribe(BaseModel):
    note_id: str
    auto_transcribe: bool = True


class TranscriptionResponse(BaseModel):
    note_id: str
    transcription: str
    success: bool


class SMSNotificationBase(BaseModel):
    phone_number: str
    message: str
    template_type: str = "notification"


class SMSNotificationCreate(SMSNotificationBase):
    event_id: Optional[int] = None


class SMSNotificationResponse(SMSNotificationBase):
    id: int
    message_id: str
    event_id: Optional[int] = None
    user_id: Optional[int] = None
    status: str
    sent_at: datetime
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SMSSendResponse(BaseModel):
    success: bool
    message_id: str
    status: str
    sent_at: str
    mock_note: str


class EventReportCreateWithVoice(EventReportBase):
    attachments: List[EventAttachmentCreate] = []
    voice_notes: List[VoiceNoteCreate] = []
