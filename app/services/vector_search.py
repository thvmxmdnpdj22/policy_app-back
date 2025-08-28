# app/services/vector_search.py

import os
import openai
from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from chromadb import PersistentClient

from app.core.config import settings
from app.models.users import User
from app.models.policy import Policy
from app.models.category import Category

# ✅ OpenAI API 키 설정
openai.api_key = os.getenv("OPENAI_API_KEY") or settings.OPENAI_API_KEY

# ✅ ChromaDB 클라이언트 연결
client = PersistentClient(path="chroma_db")
collection = client.get_or_create_collection(name="policy_embeddings")


# ===== Embedding =====
def get_openai_embedding(text: str) -> List[float]:
    """텍스트를 OpenAI 임베딩 벡터로 변환"""
    resp = openai.Embedding.create(model="text-embedding-ada-002", input=text)
    return resp["data"][0]["embedding"]


# ===== 내부 유틸 =====
def _pack_results(results) -> List[Tuple[str, float, Dict]]:
    """
    Chroma query 결과를 (policy_id, distance, metadata) 튜플 리스트로 변환.
    거리(distance)는 낮을수록 유사함.
    """
    items: List[Tuple[str, float, Dict]] = []
    if not results or not results.get("ids"):
        return items

    ids = results["ids"][0]
    dists = results.get("distances", [[None]])[0]
    metas = results.get("metadatas", [[{}]])[0]

    for i in range(len(ids)):
        pid = ids[i]
        dist = dists[i] if i < len(dists) and dists[i] is not None else 0.0
        md = metas[i] if i < len(metas) else {}
        items.append((pid, dist, md))
    return items


def _dedupe_sort_truncate(items: List[Tuple[str, float, Dict]], top_k: int) -> List[Dict]:
    """
    거리(오름차순) 정렬 → policy_id 중복 제거 → 상위 top_k만 반환.
    (카테고리는 여기선 채우지 않음)
    """
    items_sorted = sorted(items, key=lambda x: (x[1], x[0]))
    seen = set()
    out: List[Dict] = []
    for pid, dist, md in items_sorted:
        if pid in seen:
            continue
        seen.add(pid)
        out.append({
            "policy_id": pid,
            "title": md.get("title", ""),
            "description": md.get("description", ""),
            "apply_url": md.get("apply_url", ""),
            "region_id": md.get("region_id"),   # 메타데이터 5자리 region_id
            "distance": dist,
        })
        if len(out) >= top_k:
            break
    return out


def _split_categories(mc: Optional[str]) -> List[str]:
    """'A, B, A' -> ['A','B'] 형태로 중복 제거하여 리스트로 변환"""
    if not mc:
        return ["미분류"]
    seen = set()
    out: List[str] = []
    for part in mc.split(","):
        t = part.strip()
        if t and t not in seen:
            seen.add(t)
            out.append(t)
    return out or ["미분류"]


def _fill_categories_from_db(db: Session, items: List[Dict]) -> None:
    """
    결과 아이템들의 policy_id를 기반으로 DB에서 Category.main_category를 조회해
    'category'를 **리스트**로 채운다(중복 제거).
    """
    if not items:
        return
    ids = [it["policy_id"] for it in items]
    rows = (
        db.query(Policy.policy_id, Category.main_category)
        .join(Category, Category.category_id == Policy.category_id, isouter=True)
        .filter(Policy.policy_id.in_(ids))
        .all()
    )
    mapping = {pid: _split_categories(mc) for pid, mc in rows}
    for it in items:
        it["category"] = mapping.get(it["policy_id"], ["미분류"])


# ===== 공개 함수 =====
def search_similar_policies(
    db: Session,
    user: Optional[User],
    query_text: str,
    top_k: int = 5,
    prefer_region: bool = True,
) -> List[Dict]:
    """
    사용자 질문과 (선택)유저 정보를 바탕으로 유사한 정책 top_k개를 벡터 DB에서 검색.

    - region_id: 5자리 EQ 필터(있으면 지역 우선) → 부족 시 전체에서 보충
    - category: 메타데이터 사용하지 않고 DB(Category.main_category)로 보강(리스트)
    """
    # 1) 쿼리 벡터
    query_embedding = get_openai_embedding(query_text)

    merged: List[Tuple[str, float, Dict]] = []

    # 2) 지역 우선 검색
    region5 = getattr(user, "region_id", None) if user else None
    if prefer_region and region5:
        try:
            regional = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where={"region_id": {"$eq": region5}},
            )
            merged.extend(_pack_results(regional))
        except Exception:
            pass  # 필터 오류 시 글로벌로 폴백

    # 3) 부족하면 전체에서 보충
    if len(merged) < top_k:
        try:
            global_res = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
            )
            merged.extend(_pack_results(global_res))
        except Exception:
            pass

    # 4) 정렬/중복제거/자르기
    items = _dedupe_sort_truncate(merged, top_k)

    # 5) 카테고리(DB) 보강 → 리스트화
    _fill_categories_from_db(db, items)

    # 6) distance 제거(디버깅용이 아니면 불필요)
    for it in items:
        it.pop("distance", None)

    return items
