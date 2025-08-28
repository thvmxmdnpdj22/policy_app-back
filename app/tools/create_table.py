# tools/create_tables.py

from app.database import engine
from app.models.base import Base

# 기존 모델들을 import 해야 Base.metadata에 등록됨
from app.models import users, policy, category, calendar, favorite, region
from app.models.eligibility import Eligibility  # 신규 추가

# 테이블 생성
print("📌 Creating all tables...")
Base.metadata.create_all(bind=engine)
print("✅ Done.")
