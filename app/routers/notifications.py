from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
import uuid

from app.db.session import get_db
from app.db.models import (
    User, EventReport, VoiceNote, SMSNotification, 
    NoteType, SMSStatus
)
from app.schemas.schemas import (
    VoiceNoteCreate, VoiceNoteResponse, 
    VoiceNoteTranscribe, TranscriptionResponse,
    SMSNotificationCreate, SMSNotificationResponse, SMSSendResponse
)
from app.auth import get_current_user
from app.services.mock_services import sms_service, voice_service

router = APIRouter(prefix="/api/notifications", tags=["通知与语音备注"])


def format_duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}秒"
    minutes = seconds // 60
    remaining_seconds = seconds % 60
    if remaining_seconds == 0:
        return f"{minutes}分钟"
    return f"{minutes}分钟{remaining_seconds}秒"


@router.post("/voice/upload", response_model=VoiceNoteResponse)
def upload_voice_note(
    voice_data: VoiceNoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event = db.query(EventReport).filter(EventReport.id == voice_data.event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="事件不存在"
        )
    
    note_id = str(uuid.uuid4())
    audio_url = voice_service.generate_mock_audio_url(note_id)
    
    try:
        note_type_enum = NoteType(voice_data.note_type)
    except ValueError:
        note_type_enum = NoteType.REPORT
    
    voice_note = VoiceNote(
        note_id=note_id,
        audio_url=audio_url,
        duration_seconds=voice_data.duration_seconds,
        event_id=voice_data.event_id,
        user_id=current_user.id,
        note_type=note_type_enum,
        title=voice_data.title or f"语音备注_{datetime.now().strftime('%Y%m%d%H%M%S')}",
    )
    
    if voice_data.auto_transcribe:
        mock_transcriptions = [
            "这里的井盖有点破损，需要尽快维修一下，不然行人容易绊倒。",
            "楼道的灯坏了好几天了，晚上走路很不方便，请尽快处理。",
            "健身区的垃圾桶已经满了，垃圾都堆在外面了，需要清理一下。",
            "我刚才检查了一下，井盖已经更换完成，现场已经清理干净。",
            "这个事件处理得很好，处置及时，效果也很好，通过复核。",
        ]
        import random
        voice_note.transcription = random.choice(mock_transcriptions)
    
    db.add(voice_note)
    db.commit()
    db.refresh(voice_note)
    
    return VoiceNoteResponse(
        id=voice_note.id,
        note_id=voice_note.note_id,
        audio_url=voice_note.audio_url,
        duration_seconds=voice_note.duration_seconds,
        note_type=voice_note.note_type.value,
        title=voice_note.title,
        event_id=voice_note.event_id,
        user_id=voice_note.user_id,
        user_name=current_user.real_name,
        transcription=voice_note.transcription,
        created_at=voice_note.created_at,
        updated_at=voice_note.updated_at,
    )


@router.post("/voice/transcribe", response_model=TranscriptionResponse)
def transcribe_voice_note(
    transcribe_data: VoiceNoteTranscribe,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    voice_note = db.query(VoiceNote).filter(
        VoiceNote.note_id == transcribe_data.note_id
    ).first()
    
    if not voice_note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="语音备注不存在"
        )
    
    if voice_note.transcription:
        return TranscriptionResponse(
            note_id=voice_note.note_id,
            transcription=voice_note.transcription,
            success=True
        )
    
    mock_transcriptions = [
        "这里的井盖有点破损，需要尽快维修一下，不然行人容易绊倒。",
        "楼道的灯坏了好几天了，晚上走路很不方便，请尽快处理。",
        "健身区的垃圾桶已经满了，垃圾都堆在外面了，需要清理一下。",
        "我刚才检查了一下，井盖已经更换完成，现场已经清理干净。",
        "这个事件处理得很好，处置及时，效果也很好，通过复核。",
    ]
    import random
    transcription = random.choice(mock_transcriptions)
    
    voice_note.transcription = transcription
    voice_note.updated_at = datetime.utcnow()
    db.commit()
    
    return TranscriptionResponse(
        note_id=voice_note.note_id,
        transcription=transcription,
        success=True
    )


@router.get("/voice/event/{event_id}", response_model=List[VoiceNoteResponse])
def get_voice_notes_by_event(
    event_id: int,
    note_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(VoiceNote).filter(VoiceNote.event_id == event_id)
    
    if note_type:
        try:
            note_type_enum = NoteType(note_type)
            query = query.filter(VoiceNote.note_type == note_type_enum)
        except ValueError:
            pass
    
    voice_notes = query.order_by(VoiceNote.created_at.desc()).all()
    
    results = []
    for voice_note in voice_notes:
        user = db.query(User).filter(User.id == voice_note.user_id).first()
        results.append(VoiceNoteResponse(
            id=voice_note.id,
            note_id=voice_note.note_id,
            audio_url=voice_note.audio_url,
            duration_seconds=voice_note.duration_seconds,
            note_type=voice_note.note_type.value,
            title=voice_note.title,
            event_id=voice_note.event_id,
            user_id=voice_note.user_id,
            user_name=user.real_name if user else None,
            transcription=voice_note.transcription,
            created_at=voice_note.created_at,
            updated_at=voice_note.updated_at,
        ))
    
    return results


@router.get("/voice/my", response_model=List[VoiceNoteResponse])
def get_my_voice_notes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    voice_notes = db.query(VoiceNote).filter(
        VoiceNote.user_id == current_user.id
    ).order_by(VoiceNote.created_at.desc()).all()
    
    results = []
    for voice_note in voice_notes:
        results.append(VoiceNoteResponse(
            id=voice_note.id,
            note_id=voice_note.note_id,
            audio_url=voice_note.audio_url,
            duration_seconds=voice_note.duration_seconds,
            note_type=voice_note.note_type.value,
            title=voice_note.title,
            event_id=voice_note.event_id,
            user_id=voice_note.user_id,
            user_name=current_user.real_name,
            transcription=voice_note.transcription,
            created_at=voice_note.created_at,
            updated_at=voice_note.updated_at,
        ))
    
    return results


@router.post("/sms/send", response_model=SMSSendResponse)
def send_sms_notification(
    sms_data: SMSNotificationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if sms_data.event_id:
        event = db.query(EventReport).filter(EventReport.id == sms_data.event_id).first()
        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="事件不存在"
            )
    
    message_id = str(uuid.uuid4())
    
    sms_notification = SMSNotification(
        message_id=message_id,
        phone_number=sms_data.phone_number,
        message=sms_data.message,
        template_type=sms_data.template_type,
        event_id=sms_data.event_id,
        user_id=current_user.id,
        status=SMSStatus.SENT,
        sent_at=datetime.utcnow(),
    )
    
    db.add(sms_notification)
    db.commit()
    
    result = sms_service.send_sms(
        phone_number=sms_data.phone_number,
        message=sms_data.message,
        template_type=sms_data.template_type,
        event_id=sms_data.event_id
    )
    
    return SMSSendResponse(
        success=result["success"],
        message_id=result["message_id"],
        status=result["status"],
        sent_at=result["sent_at"],
        mock_note=result["mock_note"]
    )


@router.get("/sms/event/{event_id}", response_model=List[SMSNotificationResponse])
def get_sms_notifications_by_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    sms_notifications = db.query(SMSNotification).filter(
        SMSNotification.event_id == event_id
    ).order_by(SMSNotification.created_at.desc()).all()
    
    results = []
    for sms in sms_notifications:
        results.append(SMSNotificationResponse(
            id=sms.id,
            message_id=sms.message_id,
            phone_number=sms.phone_number,
            message=sms.message,
            template_type=sms.template_type,
            event_id=sms.event_id,
            user_id=sms.user_id,
            status=sms.status.value,
            sent_at=sms.sent_at,
            delivered_at=sms.delivered_at,
            read_at=sms.read_at,
            created_at=sms.created_at,
        ))
    
    return results


@router.get("/sms/my", response_model=List[SMSNotificationResponse])
def get_my_sms_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    sms_notifications = db.query(SMSNotification).filter(
        SMSNotification.user_id == current_user.id
    ).order_by(SMSNotification.created_at.desc()).limit(50).all()
    
    results = []
    for sms in sms_notifications:
        results.append(SMSNotificationResponse(
            id=sms.id,
            message_id=sms.message_id,
            phone_number=sms.phone_number,
            message=sms.message,
            template_type=sms.template_type,
            event_id=sms.event_id,
            user_id=sms.user_id,
            status=sms.status.value,
            sent_at=sms.sent_at,
            delivered_at=sms.delivered_at,
            read_at=sms.read_at,
            created_at=sms.created_at,
        ))
    
    return results


@router.get("/sms/{message_id}", response_model=SMSNotificationResponse)
def get_sms_notification_detail(
    message_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    sms_notification = db.query(SMSNotification).filter(
        SMSNotification.message_id == message_id
    ).first()
    
    if not sms_notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="短信通知不存在"
        )
    
    return SMSNotificationResponse(
        id=sms_notification.id,
        message_id=sms_notification.message_id,
        phone_number=sms_notification.phone_number,
        message=sms_notification.message,
        template_type=sms_notification.template_type,
        event_id=sms_notification.event_id,
        user_id=sms_notification.user_id,
        status=sms_notification.status.value,
        sent_at=sms_notification.sent_at,
        delivered_at=sms_notification.delivered_at,
        read_at=sms_notification.read_at,
        created_at=sms_notification.created_at,
    )
