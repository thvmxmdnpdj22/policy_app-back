from sqlalchemy import Column, Integer, String, Date, TIMESTAMP, ForeignKey
from sqlalchemy.sql import func
from app.models.base import Base
from sqlalchemy.orm import relationship
from app.models.chat import ChatSession
from .policy_view_log import PolicyViewLog
from app.models.region import Region


class User(Base):
    __tablename__ = "Users"

    user_id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False)
    birth_date = Column(Date, nullable=False)
    region_id = Column(String(5), ForeignKey("Region.region_id"), nullable=True)
    education_level = Column(String(100), nullable=True)
    marital_status = Column(String(100), nullable=True)
    employment_status = Column(String(100), nullable=True)
    major_field = Column(String(100), nullable=True)
    special_field = Column(String(100), nullable=True)
    income_level = Column(String(100), nullable=True)
    create_at = Column(TIMESTAMP, server_default=func.now())
    update_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    chatsessions = relationship("ChatSession", back_populates="user")
    
    view_logs = relationship("PolicyViewLog", back_populates="user", cascade="all, delete-orphan")
    
    region = relationship("Region", lazy="joined")
    
