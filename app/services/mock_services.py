from datetime import datetime
from typing import Optional, Dict, Any, List
import uuid
import json


class MockSMSService:
    """
    Mock 短信通知服务
    模拟短信发送、状态查询等功能
    """
    
    def __init__(self):
        self.sent_messages: List[Dict[str, Any]] = []
        self.message_status: Dict[str, str] = {}
    
    def send_sms(
        self,
        phone_number: str,
        message: str,
        template_type: str = "notification",
        event_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        模拟发送短信
        
        Args:
            phone_number: 目标手机号
            message: 短信内容
            template_type: 模板类型 (notification, dispatch, disposal, audit)
            event_id: 关联的事件ID
        
        Returns:
            包含发送结果的字典
        """
        message_id = str(uuid.uuid4())
        timestamp = datetime.utcnow()
        
        sms_record = {
            "message_id": message_id,
            "phone_number": phone_number,
            "message": message,
            "template_type": template_type,
            "event_id": event_id,
            "status": "sent",
            "sent_at": timestamp,
            "delivered_at": None,
            "read_at": None,
        }
        
        self.sent_messages.append(sms_record)
        self.message_status[message_id] = "sent"
        
        print(f"[Mock SMS] 发送短信到 {phone_number}: {message[:50]}...")
        
        return {
            "success": True,
            "message_id": message_id,
            "status": "sent",
            "sent_at": timestamp.isoformat(),
            "mock_note": "这是模拟短信，实际生产环境需要集成真实短信网关"
        }
    
    def get_message_status(self, message_id: str) -> Optional[Dict[str, Any]]:
        """
        查询短信状态
        """
        for msg in self.sent_messages:
            if msg["message_id"] == message_id:
                return {
                    "message_id": msg["message_id"],
                    "phone_number": msg["phone_number"],
                    "status": msg["status"],
                    "sent_at": msg["sent_at"].isoformat() if msg["sent_at"] else None,
                    "delivered_at": msg["delivered_at"].isoformat() if msg["delivered_at"] else None,
                }
        return None
    
    def get_messages_by_event(self, event_id: int) -> List[Dict[str, Any]]:
        """
        获取指定事件的所有短信记录
        """
        return [
            {
                "message_id": msg["message_id"],
                "phone_number": msg["phone_number"],
                "message": msg["message"],
                "template_type": msg["template_type"],
                "status": msg["status"],
                "sent_at": msg["sent_at"].isoformat() if msg["sent_at"] else None,
            }
            for msg in self.sent_messages
            if msg["event_id"] == event_id
        ]
    
    def generate_sms_template(self, template_type: str, **kwargs) -> str:
        """
        生成短信模板内容
        """
        templates = {
            "event_reported": "【社区网格】您上报的事件「{title}」已提交成功，等待分派处理。事件ID: {event_id}",
            "event_dispatched": "【社区网格】事件「{title}」已分派给处置员 {disposal_name}，请耐心等待处理。",
            "task_received": "【社区网格】您有新的处置任务：「{title}」，请及时处理。优先级: {priority}",
            "disposal_submitted": "【社区网格】您的事件「{title}」处置结果已提交，等待复核。",
            "audit_approved": "【社区网格】您上报的事件「{title}」已复核通过，事件已关闭。感谢您的参与！",
            "audit_rejected": "【社区网格】您上报的事件「{title}」复核退回，请重新处置。原因: {reason}",
        }
        
        template = templates.get(template_type, "【社区网格】您有一条新消息，请查看社区网格平台。")
        return template.format(**kwargs)


class MockVoiceNoteService:
    """
    Mock 语音备注服务
    模拟语音录制、上传、转录、播放等功能
    """
    
    def __init__(self):
        self.voice_notes: Dict[str, Dict[str, Any]] = {}
        self.transcriptions: Dict[str, str] = {}
    
    def upload_voice_note(
        self,
        audio_url: str,
        duration_seconds: int,
        event_id: int,
        user_id: int,
        note_type: str = "report",
        title: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        模拟上传语音备注
        
        Args:
            audio_url: 音频文件URL (Mock中使用模拟URL)
            duration_seconds: 音频时长(秒)
            event_id: 关联的事件ID
            user_id: 上传用户ID
            note_type: 备注类型 (report, dispatch, disposal, audit)
            title: 备注标题
        
        Returns:
            包含上传结果的字典
        """
        note_id = str(uuid.uuid4())
        timestamp = datetime.utcnow()
        
        voice_note = {
            "note_id": note_id,
            "audio_url": audio_url,
            "duration_seconds": duration_seconds,
            "event_id": event_id,
            "user_id": user_id,
            "note_type": note_type,
            "title": title or f"语音备注_{timestamp.strftime('%Y%m%d%H%M%S')}",
            "transcription": None,
            "created_at": timestamp,
        }
        
        self.voice_notes[note_id] = voice_note
        
        print(f"[Mock Voice] 上传语音备注: {voice_note['title']} ({duration_seconds}秒)")
        
        return {
            "success": True,
            "note_id": note_id,
            "audio_url": audio_url,
            "duration_seconds": duration_seconds,
            "created_at": timestamp.isoformat(),
            "mock_note": "这是模拟语音备注，实际生产环境需要集成语音服务"
        }
    
    def transcribe_voice(self, note_id: str) -> Optional[str]:
        """
        模拟语音转文字 (Mock实现)
        """
        if note_id not in self.voice_notes:
            return None
        
        mock_transcriptions = [
            "这里的井盖有点破损，需要尽快维修一下，不然行人容易绊倒。",
            "楼道的灯坏了好几天了，晚上走路很不方便，请尽快处理。",
            "健身区的垃圾桶已经满了，垃圾都堆在外面了，需要清理一下。",
            "我刚才检查了一下，井盖已经更换完成，现场已经清理干净。",
            "这个事件处理得很好，处置及时，效果也很好，通过复核。",
        ]
        
        import random
        transcription = random.choice(mock_transcriptions)
        
        self.voice_notes[note_id]["transcription"] = transcription
        self.transcriptions[note_id] = transcription
        
        print(f"[Mock Voice] 语音转文字结果: {transcription}")
        
        return transcription
    
    def get_voice_note(self, note_id: str) -> Optional[Dict[str, Any]]:
        """
        获取语音备注详情
        """
        note = self.voice_notes.get(note_id)
        if note:
            return {
                "note_id": note["note_id"],
                "audio_url": note["audio_url"],
                "duration_seconds": note["duration_seconds"],
                "event_id": note["event_id"],
                "user_id": note["user_id"],
                "note_type": note["note_type"],
                "title": note["title"],
                "transcription": note.get("transcription"),
                "created_at": note["created_at"].isoformat() if note["created_at"] else None,
            }
        return None
    
    def get_voice_notes_by_event(self, event_id: int) -> List[Dict[str, Any]]:
        """
        获取指定事件的所有语音备注
        """
        notes = []
        for note_id, note in self.voice_notes.items():
            if note["event_id"] == event_id:
                notes.append({
                    "note_id": note["note_id"],
                    "audio_url": note["audio_url"],
                    "duration_seconds": note["duration_seconds"],
                    "note_type": note["note_type"],
                    "title": note["title"],
                    "transcription": note.get("transcription"),
                    "created_at": note["created_at"].isoformat() if note["created_at"] else None,
                })
        return sorted(notes, key=lambda x: x["created_at"], reverse=True)
    
    def generate_mock_audio_url(self, note_id: str) -> str:
        """
        生成模拟音频URL
        """
        return f"https://picsum.photos/audio/{note_id}.mp3?mock=true"
    
    def format_duration(self, seconds: int) -> str:
        """
        格式化时长显示
        """
        if seconds < 60:
            return f"{seconds}秒"
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        if remaining_seconds == 0:
            return f"{minutes}分钟"
        return f"{minutes}分钟{remaining_seconds}秒"


sms_service = MockSMSService()
voice_service = MockVoiceNoteService()
