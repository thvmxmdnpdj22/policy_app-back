# app/models/favorite.py
from sqlalchemy import Column, Integer, ForeignKey, DateTime, String
from datetime import datetime
from app.models.base import Base

class Favorite(Base):
    __tablename__ = "Favorite"

    favorite_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    policy_id = Column(String(200), ForeignKey("Policies.policy_id"), nullable=False)
    save_at = Column(DateTime, default=datetime.utcnow)
