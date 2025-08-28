# app/schemas/eligibility.py
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict

class EligibilityRule(BaseModel):
    region: Optional[str] = None
    min_age: Optional[int] = None
    max_age: Optional[int] = None
    min_income: Optional[int] = None
    max_income: Optional[int] = None
    education: Optional[str] = None
    major: Optional[str] = None
    employment_status: Optional[str] = None
    specialization: Optional[str] = None
    additional_requirements: Optional[str] = None
    restricted_targets: Optional[str] = None

    # 라벨
    education_label: Optional[str] = None
    major_label: Optional[str] = None
    employment_status_labels: Optional[List[str]] = None

    model_config = ConfigDict(from_attributes=True)

class EligibilityProfile(BaseModel):
    # 인라인 프로필이 필요하면 정의 (이미 있다면 유지)
    income: Optional[int] = None
    # ...

class EligibilityCheckRequest(BaseModel):
    policy_id: str
    user_id: Optional[int] = None
    profile: Optional[EligibilityProfile] = None

class EligibilityCheckResult(BaseModel):
    eligible: bool        # 과거 UI 호환
    reasons: List[str] = []
    fields: Dict[str, bool] = {}
    result: Dict[str, bool] = {}  # 과거 UI 호환

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
