from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import relationship
from app.models.base import Base

class Category(Base):
    __tablename__ = "Category" 

    category_id = Column(Integer, primary_key=True, index=True)
    main_category = Column(String(100), nullable=False)
    sub_category = Column(String(100), nullable=True)

    # 관계 설정
    policies = relationship("Policy", back_populates="category")