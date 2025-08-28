# app/services/embedding_service.py

import os
import time
import openai
import chromadb
from app.models.policy import Policy
from sqlalchemy.orm import Session, joinedload
from app.core.config import settings
from openai.error import RateLimitError, APIError

# ✅ OpenAI API 키 설정
openai.api_key = settings.OPENAI_API_KEY
print("🔑 OpenAI 키 확인:", openai.api_key)
print("📦 DB 연결 확인:", settings.DATABASE_URL)

# ✅ Chroma 최신 방식으로 PersistentClient 생성
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="policy_embeddings")

# ✅ 단일 텍스트 임베딩 함수 (재시도 포함)
def embed_text(text: str, max_retries=3) -> list[float] | None:
    for attempt in range(max_retries):
        try:
            response = openai.Embedding.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response["data"][0]["embedding"]
        except (RateLimitError, APIError) as e:
            print(f"⚠️ 임베딩 시도 {attempt+1} 실패: {e}")
            time.sleep(2 ** attempt)  # 지수 백오프 (1초 → 2초 → 4초)
        except Exception as e:
            print(f"❌ 예외 발생: {e}")
            return None
    print("❌ 최대 재시도 횟수 초과. 임베딩 실패")
    return None

# ✅ 전체 정책 임베딩 및 저장
def embed_and_store_policies(db: Session):
    # ✅ 카테고리 조인 추가
    policies = db.query(Policy).options(joinedload(Policy.category)).all()
    success_count = 0

    for p in policies:
        # ✅ 디버깅 로그: 각 정책의 category_id 및 main_category 출력
        #지금은 직렬처리인데 병렬처리하면 더 빠를 것 같다
        print(f"📌 {p.policy_id}: category_id={p.category_id}, main_category={getattr(p.category, 'main_category', None)}")

        embedding = embed_text(p.description)
        if embedding is None:
            print(f"❌ {p.policy_id} 임베딩 실패")
            continue

        collection.add(
            documents=[p.description],
            embeddings=[embedding],
            ids=[str(p.policy_id)],
            metadatas=[{
                "title": p.title,
                "description": p.description,
                "apply_url": p.apply_url,
                "region_id": p.region_id,
                "category": (
                    p.category.main_category.strip()
                    if p.category and p.category.main_category and p.category.main_category.strip()
                    else "기타"
                )
            }]
        )

        success_count += 1
        time.sleep(0.5)

    print(f"✅ {success_count}개의 정책 임베딩 완료 및 저장 완료")
