from sqlalchemy import Column, Integer, ForeignKey, DateTime, String
from sqlalchemy.orm import relationship
from app.models.base import Base

class PolicyViewLog(Base):
    __tablename__ = "PolicyViewLog"

    log_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.user_id"))
    policy_id = Column(String(200), ForeignKey("Policies.policy_id"), nullable=False)
    viewed_at = Column(DateTime)
    age_group = Column(String(10))

    # ✅ 관계 설정 (선택사항)
    policy = relationship("Policy", back_populates="view_logs", lazy="joined")
    user = relationship("User", back_populates="view_logs", lazy="joined")
