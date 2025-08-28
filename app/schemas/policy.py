from datetime import date
from typing import Optional, List
from pydantic import BaseModel
from .eligibility import EligibilityRule

class PolicyCard(BaseModel):
    title: str
    policy_id: str
    description: str
    category: List[str]
    views: int | None = None  # 인기 API에서 뷰수를 같이 보여주고 싶으면


class PolicyViewLogCreate(BaseModel):
    user_id: int
    policy_id: str


class PolicyOut(BaseModel):
    policy_id: str
    title: str
    description: str
    apply_url: str
    category: Optional[List[str]] = None
    region: Optional[str] = None  

    class Config:
        orm_mode = True
class PolicyListOut(BaseModel):
    items: List[PolicyOut]
    total: int        

class PolicyDetailOut(BaseModel):
    policy_id: str
    title: str
    description: Optional[str] = None
    apply_url: Optional[str] = None
    documents: Optional[str] = None
    apply_process: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    # 분류/지역
    main_category: Optional[str] = None
    sub_category: Optional[str] = None
    region: Optional[str] = None  

    # 부가
    views: int = 0
    is_favorited: bool = False

    # 옵션 블록
    eligibility: Optional[EligibilityRule] = None
    similar_policies: List[dict] = []   # 필요시 나중에 구조 정의
    
    class Config:
        from_attributes = True