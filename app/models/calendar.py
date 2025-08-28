# app/models/calendar.py
from sqlalchemy import Column, Integer, Date, Text, ForeignKey, String
from app.models.base import Base
from sqlalchemy.orm import relationship

class Calendar(Base):
    __tablename__ = "Calendar"

    calendar_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.user_id"))
    policy_id = Column(String(200), ForeignKey("Policies.policy_id"))
    start_date = Column(Date)
    end_date = Column(Date)
    memo = Column(Text)
    event_type = Column(String(255))
    b_start_date = Column(Date)
    b_end_date = Column(Date)
    
    policy = relationship("Policy")
