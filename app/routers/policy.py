# app/routers/policy.py
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload
from app.services.region_service import get_region_names_by_ids
from app.database import get_db
from app.models.policy import Policy
from app.models.policy_view_log import PolicyViewLog
from app.models.category import Category
from app.models.region import Region
from app.models.favorite import Favorite
from app.models.eligibility import Eligibility
from app.models.users import User
from app.services.label_service import map_education, map_major, map_employment_status
from app.schemas.policy import (
    PolicyCard,
    PolicyViewLogCreate,
    PolicyOut,
    PolicyDetailOut,
)
from app.schemas.eligibility import EligibilityRule
from app.utils.age import calculate_age, get_age_group

router = APIRouter(prefix="/policy", tags=["Policy"])


@router.get("")  # 가변 응답(배열 or dict)을 허용하기 위해 response_model 미지정
def get_policies(
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1),
    search: Optional[str] = None,
    main_category: Optional[str] = None,  # ✅ 프론트에서 보내는 카테고리명
    with_total: int = Query(0, ge=0, le=1, description="1이면 {items,total} 반환, 기본 0"),
    db: Session = Depends(get_db),
):
    """
    정책 목록 조회 (검색 + 페이지네이션)
    - 기본: [PolicyOut, ...]
    - with_total=1: { items: [PolicyOut,...], total: int }
    """
    offset = (page - 1) * limit

    # 1) 공통 필터
    filters = []
    if search:
        like = f"%{search}%"
        filters.append(or_(Policy.title.ilike(like), Policy.description.ilike(like)))

    # ✅ 메인 카테고리 필터 (카테고리 없는 정책도 보여주려면 outerjoin과 함께 사용)
    if main_category:
        filters.append(Category.main_category.ilike(f"%{main_category}%"))

    # 2) 기본 쿼리 (카테고리 없는 정책도 포함)
    base_query = db.query(Policy).outerjoin(Category).filter(*filters)

    # 3) total 계산 (OUTER JOIN 중복 방지: distinct)
    total = (
        db.query(func.count(func.distinct(Policy.policy_id)))
        .select_from(Policy)
        .outerjoin(Category)
        .filter(*filters)
        .scalar()
    )

    # 4) 페이지 데이터
    rows = (
        base_query.order_by(Policy.policy_id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    items: List[PolicyOut] = [
        PolicyOut(
            policy_id=p.policy_id,
            title=p.title,
            description=p.description,
            apply_url=p.apply_url,
            category=[c.strip() for c in p.category.main_category.split(",")]
                    if getattr(p, "category", None) and p.category.main_category else ["미분류"],
            region=get_region_names_by_ids(db, p.region_id) if p.region_id else "지역 정보 없음",
        )
        for p in rows
    ]

    if with_total == 1:
        return {"items": items, "total": int(total or 0)}
    return items


@router.get("/popular", response_model=List[PolicyCard])
def get_popular_policies(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    def rows_by_age_group(age_group: str):
        subq = (
            db.query(
                PolicyViewLog.policy_id.label("pid"),
                func.count(PolicyViewLog.log_id).label("views"),
            )
            .filter(PolicyViewLog.age_group == age_group)
            .group_by(PolicyViewLog.policy_id)
            .order_by(func.count(PolicyViewLog.log_id).desc())
            .limit(3)
            .subquery()
        )
        return (
            db.query(Policy, subq.c.views)
            .join(subq, Policy.policy_id == subq.c.pid)
            .options(joinedload(Policy.category))
            .order_by(subq.c.views.desc())
            .all()
        )

    def rows_overall():
        subq = (
            db.query(
                PolicyViewLog.policy_id.label("pid"),
                func.count(PolicyViewLog.log_id).label("views"),
            )
            .group_by(PolicyViewLog.policy_id)
            .order_by(func.count(PolicyViewLog.log_id).desc())
            .limit(3)
            .subquery()
        )
        return (
            db.query(Policy, subq.c.views)
            .join(subq, Policy.policy_id == subq.c.pid)
            .options(joinedload(Policy.category))
            .order_by(subq.c.views.desc())
            .all()
        )

    if user_id is not None:
        user = db.query(User).filter(User.user_id == user_id).first()
        if user and user.birth_date:
            age = calculate_age(user.birth_date)
            age_group = get_age_group(age)
            if age_group and age_group != "비해당":
                rows = rows_by_age_group(age_group)
                if rows:
                    return [
                        PolicyCard(
                            title=p.title,
                            policy_id=p.policy_id,
                            description=p.description,
                            category=[c.strip() for c in (p.category.main_category.split(",") if p.category and p.category.main_category else ["미분류"])],
                            views=views,
                        )
                        for p, views in rows
                    ]
        rows = rows_overall()
    else:
        rows = rows_overall()

    return [
        PolicyCard(
            title=p.title,
            policy_id=p.policy_id,
            description=p.description,
            category=[c.strip() for c in (p.category.main_category.split(",") if p.category and p.category.main_category else ["미분류"])],
            views=views,
        )
        for p, views in rows
    ]


@router.post("/viewlog")
def create_view_log(log: PolicyViewLogCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == log.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")

    age = calculate_age(user.birth_date)
    age_group = get_age_group(age)

    new_log = PolicyViewLog(
        user_id=log.user_id,
        policy_id=log.policy_id,
        age_group=age_group,
    )
    db.add(new_log)
    db.commit()
    return {"ok": True, "message": "조회 로그가 기록되었습니다."}


@router.get("/{policy_id}", response_model=PolicyDetailOut)
def get_policy_detail(
    policy_id: str,
    user_id: Optional[int] = Query(default=None, description="찜 여부 판단용(선택)"),
    include_eligibility: bool = Query(default=True, description="자격요건 블록 포함"),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Policy, Category, Region)
        .join(Category, Category.category_id == Policy.category_id, isouter=True)
        .join(Region, Region.region_id == Policy.region_id, isouter=True)
        .filter(Policy.policy_id == policy_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="정책을 찾을 수 없습니다.")

    policy, category, region = row

    views = (
        db.query(func.count(PolicyViewLog.log_id))
        .filter(PolicyViewLog.policy_id == policy_id)
        .scalar()
        or 0
    )

    is_favorited = False
    if user_id is not None:
        is_favorited = (
            db.query(Favorite)
            .filter_by(user_id=user_id, policy_id=policy_id)
            .first()
            is not None
        )

    elig_rule = None
    if include_eligibility:
        r = db.query(Eligibility).filter(Eligibility.policy_id == policy_id).first()
        if r:
            elig_rule = EligibilityRule(
                region=get_region_names_by_ids(db, r.region_id) if r.region_id else None,
                min_age=r.min_age,
                max_age=r.max_age,
                min_income=r.min_income,
                max_income=r.max_income,
                education_label=map_education(r.education or ""),
                major_label=map_major(r.major or ""),
                employment_status_labels=map_employment_status(r.employment_status or ""),
                specialization=r.specialization,
                additional_requirements=r.additional_requirements,
                restricted_targets=r.restricted_targets,
            )

    return PolicyDetailOut(
        policy_id=policy.policy_id,
        title=policy.title,
        description=policy.description,
        apply_url=policy.apply_url,
        documents=policy.documents,
        apply_process=policy.apply_process,
        start_date=policy.start_date,
        end_date=policy.end_date,
        main_category=policy.category.main_category if policy.category else "미분류",
        sub_category=policy.category.sub_category if policy.category else "미분류",
        region=get_region_names_by_ids(db, policy.region_id) if policy.region_id else "지역 정보 없음",
        views=views,
        is_favorited=is_favorited,
        eligibility=elig_rule,
        similar_policies=[],
    )
