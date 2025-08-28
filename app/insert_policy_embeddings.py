# insert_policy_embeddings.py

from chromadb import PersistentClient
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction  # ✅ OpenAI 임베딩 함수 import
from app.database import SessionLocal
from app.models.policy import Policy
import uuid
import os

# ✅ 1. OpenAI 임베딩 함수 정의 (API 키는 환경 변수에서 불러옴)
embedding_fn = OpenAIEmbeddingFunction(api_key=os.environ["OPENAI_API_KEY"])

# ✅ 2. ChromaDB 클라이언트 생성 (로컬 폴더에 영구 저장)
client = PersistentClient(path="chroma_db")

# ✅ 3. 기존에 같은 이름의 컬렉션이 있다면 삭제 후 재생성
client.delete_collection("policy_embeddings")
collection = client.get_or_create_collection(
    name="policy_embeddings",
    embedding_function=embedding_fn  # 임베딩 함수 연결
)

# ✅ 4. DB 세션 시작 및 정책 불러오기
db = SessionLocal()
policies = db.query(Policy).all()

# ✅ 5. 정책 설명(description)을 임베딩할 텍스트로 설정
texts = [p.description for p in policies]

# ✅ 6. 정책별 메타데이터 구성 (카테고리, 제목 등)
metadatas = [
    {
        "title": p.title,
        "description": p.description,
        "apply_url": p.apply_url,
        "category": p.category.main_category if p.category else "미분류"
    }
    for p in policies
]

# ✅ 7. 각 정책에 대해 고유 ID 설정 (policy_id가 없으면 UUID 생성)
ids = [str(p.policy_id) if p.policy_id else str(uuid.uuid4()) for p in policies]

# ✅ 8. ChromaDB에 텍스트 + 메타데이터 + ID 삽입
collection.add(
    documents=texts,     # 문서(설명) 리스트
    metadatas=metadatas, # 정책에 대한 부가정보
    ids=ids              # 각 정책을 식별할 고유 ID
)

# ✅ 9. 완료 메시지 출력
print(f"✅ {len(texts)}개의 정책이 벡터 DB에 성공적으로 등록되었습니다.")
