# app/services/calendar_service.py
from sqlalchemy.orm import Session
from app.models.calendar import Calendar
from app.models.policy import Policy

def add_policy_to_calendar(db: Session, user_id: int, policy: Policy):
    """정책의 시작/종료일을 사용해 캘린더에 저장 (중복 방지)"""
    if not policy or not policy.start_date or not policy.end_date:
        return False

    exists = (
        db.query(Calendar)
        .filter(Calendar.user_id == user_id, Calendar.policy_id == str(policy.policy_id))
        .first()
    )
    if exists:
        return True  # 이미 있음

    entry = Calendar(
        user_id=user_id,
        policy_id=str(policy.policy_id),
        start_date=policy.start_date,
        end_date=policy.end_date,
    )
    db.add(entry)
    db.commit()
    return True

def delete_policy_from_calendar(db: Session, user_id: int, policy_id: str):
    """찜 제거 시 일정도 함께 삭제"""
    q = (
        db.query(Calendar)
        .filter(Calendar.user_id == user_id, Calendar.policy_id == str(policy_id))
    )
    if q.first():
        q.delete()
        db.commit()
        return True
    return False
