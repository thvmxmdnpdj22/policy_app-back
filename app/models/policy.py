# app/models/policy.py
from sqlalchemy import Column, Integer, String, Text, Date, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base
from app.models.eligibility import Eligibility

class Policy(Base):
    __tablename__ = "Policies"

    policy_id = Column(String(200), primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    apply_url = Column(String(300))
    documents = Column(Text)
    start_date = Column(Date)
    end_date = Column(Date)
    apply_process = Column(Text)

    region_id = Column(String(10), ForeignKey("Region.region_id"))
    category_id = Column(Integer, ForeignKey("Category.category_id"))

    category = relationship("Category", back_populates="policies")
    view_logs = relationship("PolicyViewLog", back_populates="policy", cascade="all, delete-orphan")
    eligibility = relationship("Eligibility", back_populates="policy")
