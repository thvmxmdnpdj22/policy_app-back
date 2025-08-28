# app/schemas/calendar.py
from pydantic import BaseModel
from datetime import date


# ✅ 수동 등록 요청용
class CalendarManualCreate(BaseModel):
    user_id: int
    policy_id: str


# ✅ 캘린더 응답용
class CalendarOut(BaseModel):
    calendar_id: int
    user_id: int
    policy_id: str
    start_date: date
    end_date: date
    title: str

    class Config:
        orm_mode = True

# ✅ 보여주기
class CalendarView(BaseModel):
    start_date: date
    end_date: date
    title: str