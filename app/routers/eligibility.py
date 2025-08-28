# app/routers/eligibility.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, date

from app.database import get_db
from app.utils.age import calculate_age
from app.schemas.eligibility import (
    EligibilityRule,
    EligibilityCheckRequest,
    EligibilityCheckResult,
)
from app.models.eligibility import Eligibility
from app.services.eligibility_service import (
    load_user_profile,
    normalize_inline_profile,
    check_eligibility,
)
from app.services.label_service import map_education, map_major, map_employment_status
from app.services.region_service import get_region_names_by_ids

# 최종 경로: /api/eligibility/*
router = APIRouter(prefix="/eligibility", tags=["Eligibility"])


@router.get("/policy/{policy_id}/rule", response_model=EligibilityRule)
def get_policy_rules(policy_id: str, db: Session = Depends(get_db)):
    """
    정책의 자격요건 '규칙' 조회
    - 규칙이 없으면 200 OK + 빈 규칙 반환 (프론트 UI가 자연스럽게 동작하도록)
    """
    rule = db.query(Eligibility).filter(Eligibility.policy_id == policy_id).first()
    if not rule:
        return EligibilityRule()

    return EligibilityRule(
        region=get_region_names_by_ids(db, rule.region_id) if rule.region_id else None,
        min_age=rule.min_age,
        max_age=rule.max_age,
        min_income=rule.min_income,
        max_income=rule.max_income,
        education=rule.education,
        major=rule.major,
        employment_status=rule.employment_status,
        specialization=rule.specialization,
        additional_requirements=rule.additional_requirements,
        restricted_targets=rule.restricted_targets,
        # 라벨들
        education_label=map_education(rule.education or ""),
        major_label=map_major(rule.major or ""),
        employment_status_labels=map_employment_status(rule.employment_status or ""),
    )


@router.post("/check", response_model=EligibilityCheckResult)
def check(request: EligibilityCheckRequest, db: Session = Depends(get_db)):
    """
    자격요건 충족 여부 체크
    """
    try:
        # 1) 프로필 준비 (그대로)
        profile: dict = {}
        if request.user_id is not None:
            profile = load_user_profile(db, request.user_id)
            if not profile:
                raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
        elif request.profile is not None:
            profile = normalize_inline_profile(db, request.profile.model_dump())
        else:
            raise HTTPException(status_code=400, detail="user_id 또는 profile 중 하나는 필요합니다.")

        # 2) birth_date → age 계산 (그대로)
        if "birth_date" in profile and "age" not in profile and profile["birth_date"]:
            bd = profile["birth_date"]
            if isinstance(bd, str):
                try:
                    bd = datetime.fromisoformat(bd).date()
                except Exception:
                    bd = None
            if isinstance(bd, date):
                profile["age"] = calculate_age(bd)

        # 3) 판정
        ok, reasons, fields = check_eligibility(db, request.policy_id, profile)

        # ✅ 스키마는 그대로 두고, 라우터에서 레거시 호환까지 맞춰서 반환
        return EligibilityCheckResult(
            eligible=ok,
            reasons=reasons,       # << 불충족 사유 상세 메시지
            fields=fields,         # 현재 표준 필드
            result=fields,         # 레거시 프론트 호환(기존 UI가 result만 읽어도 OK)
        )

    except HTTPException:
        raise
    except Exception as e:
        print("[eligibility.check] internal error:", repr(e))
        raise HTTPException(status_code=500, detail=f"내부 오류: {e}")
