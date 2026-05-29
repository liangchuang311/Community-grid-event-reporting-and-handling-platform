from datetime import datetime
from sqlalchemy.orm import Session
from app.db.session import engine, SessionLocal
from app.db.models import Base, User, GridArea, EventReport, EventAttachment, UserRole, EventStatus, EventCategory
from app.auth import get_password_hash


def create_seed_data():
    db: Session = SessionLocal()
    
    try:
        print("开始创建种子数据...")
        
        grids = [
            GridArea(id=1, name="阳光社区", code="GRID-001", description="阳光社区总网格"),
            GridArea(id=2, name="阳光社区一网格", code="GRID-001-01", description="东区1-10号楼", parent_id=1),
            GridArea(id=3, name="阳光社区二网格", code="GRID-001-02", description="西区11-20号楼", parent_id=1),
            GridArea(id=4, name="阳光社区三网格", code="GRID-001-03", description="商业区及周边", parent_id=1),
        ]
        for grid in grids:
            existing = db.query(GridArea).filter(GridArea.code == grid.code).first()
            if not existing:
                db.add(grid)
        db.commit()
        print("网格数据创建完成")
        
        users = [
            {
                "username": "reporter1",
                "password": "123456",
                "real_name": "张网格员",
                "phone": "13800138001",
                "role": UserRole.REPORTER,
                "grid_id": 2
            },
            {
                "username": "reporter2",
                "password": "123456",
                "real_name": "李网格员",
                "phone": "13800138002",
                "role": UserRole.REPORTER,
                "grid_id": 3
            },
            {
                "username": "dispatcher",
                "password": "123456",
                "real_name": "王调度员",
                "phone": "13800138003",
                "role": UserRole.DISPATCHER,
                "grid_id": 1
            },
            {
                "username": "disposal1",
                "password": "123456",
                "real_name": "赵维修",
                "phone": "13800138004",
                "role": UserRole.DISPOSAL,
                "grid_id": 1
            },
            {
                "username": "disposal2",
                "password": "123456",
                "real_name": "钱保洁",
                "phone": "13800138005",
                "role": UserRole.DISPOSAL,
                "grid_id": 1
            },
            {
                "username": "auditor",
                "password": "123456",
                "real_name": "孙督办",
                "phone": "13800138006",
                "role": UserRole.AUDITOR,
                "grid_id": 1
            },
        ]
        
        for user_data in users:
            existing = db.query(User).filter(User.username == user_data["username"]).first()
            if not existing:
                user = User(
                    username=user_data["username"],
                    password_hash=get_password_hash(user_data["password"]),
                    real_name=user_data["real_name"],
                    phone=user_data["phone"],
                    role=user_data["role"],
                    grid_id=user_data["grid_id"]
                )
                db.add(user)
        db.commit()
        print("用户数据创建完成")
        
        reporter1 = db.query(User).filter(User.username == "reporter1").first()
        
        sample_events = [
            {
                "title": "3号楼前井盖破损",
                "description": "3号楼前人行道路面井盖有破损，存在安全隐患",
                "category": EventCategory.INFRASTRUCTURE,
                "location_text": "阳光社区一网格 3号楼前人行道",
                "status": EventStatus.REPORTED,
                "reporter_id": reporter1.id if reporter1 else 1,
                "grid_id": 2,
                "attachments": [
                    {
                        "attachment_type": "image",
                        "url": "https://picsum.photos/400/300?random=1",
                        "description": "井盖破损现场照片"
                    }
                ]
            },
            {
                "title": "5号楼楼道灯不亮",
                "description": "5号楼2单元楼道灯损坏，晚上很暗",
                "category": EventCategory.INFRASTRUCTURE,
                "location_text": "阳光社区一网格 5号楼2单元",
                "status": EventStatus.REPORTED,
                "reporter_id": reporter1.id if reporter1 else 1,
                "grid_id": 2,
                "attachments": []
            },
            {
                "title": "健身区垃圾堆积",
                "description": "小区健身区垃圾桶已满，垃圾堆积在周围",
                "category": EventCategory.ENVIRONMENT,
                "location_text": "阳光社区二网格 健身广场",
                "status": EventStatus.DISPATCHED,
                "reporter_id": reporter1.id if reporter1 else 1,
                "grid_id": 3,
                "attachments": []
            }
        ]
        
        for event_data in sample_events:
            attachments_data = event_data.pop("attachments", [])
            existing = db.query(EventReport).filter(EventReport.title == event_data["title"]).first()
            if not existing:
                event = EventReport(**event_data)
                db.add(event)
                db.flush()
                
                for attach_data in attachments_data:
                    attachment = EventAttachment(
                        event_id=event.id,
                        **attach_data
                    )
                    db.add(attachment)
        
        db.commit()
        print("示例事件数据创建完成")
        
        print("\n种子数据创建完成！")
        print("\n测试账号：")
        print("  网格员: reporter1 / 123456 (张网格员)")
        print("  网格员: reporter2 / 123456 (李网格员)")
        print("  分派员: dispatcher / 123456 (王调度员)")
        print("  处置员: disposal1 / 123456 (赵维修)")
        print("  处置员: disposal2 / 123456 (钱保洁)")
        print("  督办员: auditor / 123456 (孙督办)")
        
    except Exception as e:
        print(f"创建种子数据失败: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    create_seed_data()
