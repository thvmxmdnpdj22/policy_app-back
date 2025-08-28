# app/schemas/user.py
from typing import Optional, List
from pydantic import BaseModel

class UserUpdateRequest(BaseModel):
    # 클라이언트가 보낼 수 있는 모든 키를 허용 (없으면 Pydantic이 버림)
    email: Optional[str] = None
    password: Optional[str] = None
    name: Optional[str] = None
    birth_date: Optional[str] = None

    # 지역 드롭다운 원본 (도/시군구)
    region1: Optional[str] = None
    region2: Optional[str] = None

    # 프론트 별칭 키들
    education: Optional[int] = None
    marital: Optional[int] = None
    jobStatus: Optional[int] = None
    job_status: Optional[int] = None
    major: Optional[int] = None
    specialty: Optional[int] = None
    incomeLevel: Optional[int] = None

    # 실제 DB 컬럼
    region_id: Optional[int] = None
    education_level: Optional[int] = None
    marital_status: Optional[int] = None
    employment_status: Optional[int] = None
    major_field: Optional[int] = None
    special_field: Optional[int] = None
    income_level: Optional[int] = None

    class Config:
        from_attributes = True


class UserResponse(BaseModel):
    user_id: int
    email: Optional[str] = None
    name: Optional[str] = None
    birth_date: Optional[str] = None
    region: Optional[str] = None

    education_level: Optional[int] = None
    marital_status: Optional[int] = None
    employment_status: Optional[int] = None
    major_field: Optional[int] = None
    special_field: Optional[int] = None
    income_level: Optional[int] = None

    education_level_label: Optional[str] = None
    major_field_label: Optional[str] = None
    employment_status_label_list: Optional[List[str]] = None

    class Config:
        from_attributes = True
