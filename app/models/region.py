from sqlalchemy import Column, String
from app.models.base import Base

class Region(Base):
    __tablename__ = "Region"

    region_id = Column(String(5), primary_key=True)
    re_name = Column(String(255), nullable=False)
    is_removed = Column(String(1), nullable=False)