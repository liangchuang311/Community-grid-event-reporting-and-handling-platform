-- 数据库初始化脚本
-- 社区网格事件上报与处理平台

-- 创建枚举类型
CREATE TYPE user_role AS ENUM ('reporter', 'dispatcher', 'disposal', 'auditor');
CREATE TYPE event_status AS ENUM ('reported', 'dispatched', 'processing', 'reviewing', 'returned', 'closed');
CREATE TYPE event_category AS ENUM ('infrastructure', 'environment', 'security', 'service', 'other');
CREATE TYPE note_type AS ENUM ('report', 'dispatch', 'disposal', 'audit');
CREATE TYPE sms_status AS ENUM ('pending', 'sent', 'delivered', 'failed');

-- 网格区域表
CREATE TABLE IF NOT EXISTS grid_areas (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    parent_id INTEGER REFERENCES grid_areas(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    real_name VARCHAR(50) NOT NULL,
    phone VARCHAR(20),
    role user_role NOT NULL,
    grid_id INTEGER REFERENCES grid_areas(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 事件报告表
CREATE TABLE IF NOT EXISTS event_reports (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    category event_category NOT NULL,
    location_text VARCHAR(200),
    location_lat VARCHAR(50),
    location_lng VARCHAR(50),
    status event_status DEFAULT 'reported' NOT NULL,
    reporter_id INTEGER REFERENCES users(id) NOT NULL,
    grid_id INTEGER REFERENCES grid_areas(id) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 事件附件表
CREATE TABLE IF NOT EXISTS event_attachments (
    id SERIAL PRIMARY KEY,
    event_id INTEGER REFERENCES event_reports(id) ON DELETE CASCADE NOT NULL,
    attachment_type VARCHAR(50) DEFAULT 'image',
    url VARCHAR(500) NOT NULL,
    description VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 分派任务表
CREATE TABLE IF NOT EXISTS dispatch_tasks (
    id SERIAL PRIMARY KEY,
    event_id INTEGER REFERENCES event_reports(id) ON DELETE CASCADE NOT NULL,
    dispatcher_id INTEGER REFERENCES users(id) NOT NULL,
    disposal_id INTEGER REFERENCES users(id) NOT NULL,
    instructions TEXT,
    priority INTEGER DEFAULT 1,
    deadline TIMESTAMP,
    received_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 处置记录表
CREATE TABLE IF NOT EXISTS disposal_records (
    id SERIAL PRIMARY KEY,
    event_id INTEGER REFERENCES event_reports(id) ON DELETE CASCADE NOT NULL,
    disposal_id INTEGER REFERENCES users(id) NOT NULL,
    description TEXT,
    before_photo_url VARCHAR(500),
    after_photo_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 审计日志表
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    event_id INTEGER REFERENCES event_reports(id) ON DELETE CASCADE NOT NULL,
    auditor_id INTEGER REFERENCES users(id) NOT NULL,
    action VARCHAR(50) NOT NULL,
    comment TEXT,
    previous_status event_status,
    new_status event_status,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 语音备注表
CREATE TABLE IF NOT EXISTS voice_notes (
    id SERIAL PRIMARY KEY,
    note_id VARCHAR(64) UNIQUE NOT NULL,
    audio_url VARCHAR(500) NOT NULL,
    duration_seconds INTEGER DEFAULT 0,
    event_id INTEGER REFERENCES event_reports(id) NOT NULL,
    user_id INTEGER REFERENCES users(id) NOT NULL,
    note_type note_type DEFAULT 'report',
    title VARCHAR(200),
    transcription TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 短信通知表
CREATE TABLE IF NOT EXISTS sms_notifications (
    id SERIAL PRIMARY KEY,
    message_id VARCHAR(64) UNIQUE NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    message VARCHAR(500) NOT NULL,
    template_type VARCHAR(50),
    event_id INTEGER REFERENCES event_reports(id),
    user_id INTEGER REFERENCES users(id),
    status sms_status DEFAULT 'sent',
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    delivered_at TIMESTAMP,
    read_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_grid_areas_code ON grid_areas(code);
CREATE INDEX IF NOT EXISTS idx_events_grid_category ON event_reports(grid_id, category);
CREATE INDEX IF NOT EXISTS idx_events_status_created ON event_reports(status, created_at);
CREATE INDEX IF NOT EXISTS idx_events_reporter ON event_reports(reporter_id);
CREATE INDEX IF NOT EXISTS idx_dispatches_disposal ON dispatch_tasks(disposal_id);
CREATE INDEX IF NOT EXISTS idx_dispatches_event ON dispatch_tasks(event_id);
CREATE INDEX IF NOT EXISTS idx_audit_event ON audit_logs(event_id);
CREATE INDEX IF NOT EXISTS idx_voice_notes_event_id ON voice_notes(event_id);
CREATE INDEX IF NOT EXISTS idx_voice_notes_user_id ON voice_notes(user_id);
CREATE INDEX IF NOT EXISTS idx_voice_notes_note_id ON voice_notes(note_id);
CREATE INDEX IF NOT EXISTS idx_sms_notifications_event_id ON sms_notifications(event_id);
CREATE INDEX IF NOT EXISTS idx_sms_notifications_phone ON sms_notifications(phone_number);
CREATE INDEX IF NOT EXISTS idx_sms_notifications_message_id ON sms_notifications(message_id);
