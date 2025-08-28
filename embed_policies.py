# embed_policies.py
from app.database import SessionLocal
from app.services.embedding_service import embed_and_store_policies
from app.core.config import settings

print("🔑 OpenAI 키 확인:", settings.OPENAI_API_KEY)
print("📦 DB 연결 확인:", settings.DATABASE_URL)


if __name__ == "__main__":
    db = SessionLocal()
    embed_and_store_policies(db)
    db.close()
    print("✅ 정책 임베딩 완료 및 저장 완료")
