# app/schemas/chat.py
from typing import List, Optional
from pydantic import BaseModel, Field
try:
    # pydantic v2 권장: ORM 변환 허용
    from pydantic import ConfigDict
    _HAS_V2 = True
except Exception:  # pydantic v1 호환
    _HAS_V2 = False


class ChatRequest(BaseModel):
    """클라이언트 → 챗봇 질문 요청 스키마"""
    question: str
    user_id: Optional[int] = None  # 로그인 안 했으면 생략


class PolicySuggestion(BaseModel):
    """챗봇이 추천하는 정책 카드 1개"""
    policy_id: Optional[str] = None
    title: str
    description: str = ""
    category: List[str] = Field(default_factory=list)
    apply_url: Optional[str] = None

    # pydantic v2에서 ORM 객체 -> 모델 변환 허용
    if _HAS_V2:
        model_config = ConfigDict(from_attributes=True)


class ChatResponse(BaseModel):
    """챗봇 응답 + 추천 정책 리스트"""
    answer: str
    policies: List[PolicySuggestion] = Field(default_factory=list)
