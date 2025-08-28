# app/routers/calendar.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from sqlalchemy import and_
from app.database import get_db
from app.models.calendar import Calendar
from app.models.policy import Policy
from app.schemas.calendar import CalendarManualCreate, CalendarOut, CalendarView
from datetime import date, datetime

router = APIRouter(prefix="/calendar", tags=["Calendar"])

# ===== 수동 캘린더 저장 =====
@router.post("/manual")
def add_policy_to_calendar_manual(data: CalendarManualCreate, db: Session = Depends(get_db)):
    exists = db.query(Calendar).filter_by(user_id=data.user_id, policy_id=data.policy_id).first()
    if exists:
        raise HTTPException(status_code=400, detail="이미 캘린더에 등록된 정책입니다.")

    policy = db.query(Policy).filter_by(policy_id=data.policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="정책을 찾을 수 없습니다.")

    if not policy.start_date or not policy.end_date:
        raise HTTPException(status_code=400, detail="해당 정책에 시작일 또는 종료일 정보가 없습니다.")

    calendar_entry = Calendar(
        user_id=data.user_id,
        policy_id=data.policy_id,
        start_date=policy.start_date,
        end_date=policy.end_date
    )
    db.add(calendar_entry)
    db.commit()
    db.refresh(calendar_entry)

    return {"ok": True, "message": "정책이 캘린더에 수동 등록되었습니다."}


# ===== 수동 삭제 =====
@router.delete("/manual")
def remove_policy_from_calendar_manual(data: CalendarManualCreate, db: Session = Depends(get_db)):
    target = db.query(Calendar).filter_by(user_id=data.user_id, policy_id=data.policy_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="캘린더에 해당 정책이 없습니다.")

    db.delete(target)
    db.commit()
    return {"ok": True, "message": "정책이 캘린더에서 제거되었습니다."}


# ===== 기존 year/month 방식 =====
def month_range(year: int, month: int):
    start = date(year, month, 1)
    next_start = date(year + (month // 12), (month % 12) + 1, 1)
    return start, next_start

@router.get("/by-month", response_model=List[CalendarView])
def get_calendar_by_month(user_id: int, year: int, month: int, db: Session = Depends(get_db)):
    try:
        start, next_start = month_range(year, month)

        rows = (
            db.query(
                Calendar.start_date,
                Calendar.end_date,
                Policy.title,
            )
            .join(Policy, Policy.policy_id == Calendar.policy_id)
            .filter(
                Calendar.user_id == user_id,
                and_(
                    Calendar.start_date < next_start,
                    Calendar.end_date >= start,
                ),
            )
            .order_by(Calendar.start_date.asc())
            .all()
        )

        return [
            CalendarView(start_date=s, end_date=e, title=t)
            for (s, e, t) in rows
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ===== 새로 추가: start/end 방식 =====
@router.get("/", response_model=List[CalendarView])
def get_calendar_range(
    user_id: int = Query(...),
    start: str = Query(..., description="YYYY-MM-DD"),
    end: str = Query(..., description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    try:
        start_date = datetime.strptime(start, "%Y-%m-%d").date()
        end_date = datetime.strptime(end, "%Y-%m-%d").date()

        rows = (
            db.query(
                Calendar.start_date,
                Calendar.end_date,
                Policy.title,
            )
            .join(Policy, Policy.policy_id == Calendar.policy_id)
            .filter(
                Calendar.user_id == user_id,
                and_(
                    Calendar.start_date <= end_date,
                    Calendar.end_date >= start_date,
                ),
            )
            .order_by(Calendar.start_date.asc())
            .all()
        )

        return [
            CalendarView(start_date=s, end_date=e, title=t)
            for (s, e, t) in rows
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
