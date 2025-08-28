# app/models/eligibility.py
from sqlalchemy import Column, Integer, String, Text, BigInteger, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base

class Eligibility(Base):
    __tablename__ = "Eligibility"

    eligibility_id     = Column(Integer, primary_key=True, index=True)
    policy_id          = Column(String(200), ForeignKey("Policies.policy_id", ondelete="CASCADE"))
    region_id          = Column(String(5), nullable=True)         # 거주지역 (법정동 코드)
    min_age            = Column(Integer, nullable=True)
    max_age            = Column(Integer, nullable=True)
    min_income         = Column(BigInteger, nullable=True)
    max_income         = Column(BigInteger, nullable=True)
    education          = Column(Text, nullable=True)               # 허용 학력(쉼표구분)
    major              = Column(Text, nullable=True)               # 허용 전공(쉼표구분)
    employment_status  = Column(Text, nullable=True)               # 허용 취업상태(쉼표구분)
    specialization     = Column(Text, nullable=True)               # 특화분야(쉼표구분)
    additional_requirements = Column(Text, nullable=True)               # 추가사항(설명)
    restricted_targets = Column(Text, nullable=True)               # 참여제한 대상(설명)

    policy = relationship("Policy", back_populates="eligibility", lazy="joined")
