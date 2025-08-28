# app/routers/favorites.py
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.favorite import Favorite
from app.models.policy import Policy
from app.models.category import Category
from app.schemas.favorite import FavoriteCreate, FavoritePolicyOut
from pydantic import BaseModel
from app.services.calendar_service import add_policy_to_calendar, delete_policy_from_calendar

router = APIRouter(prefix="/favorites", tags=["Favorites"])

class FavoriteListOut(BaseModel):
    items: List[FavoritePolicyOut]
    total: int

# ===== 찜 추가 =====
@router.post("/")
def add_favorite(fav: FavoriteCreate, db: Session = Depends(get_db)):
    """
    body: FavoriteCreate(user_id: int, policy_id: str, save_to_calendar: Optional[bool] = False)
    """
    # policy_id를 문자열로 강제 통일
    policy_id = str(fav.policy_id)

    exists = (
        db.query(Favorite)
        .filter(Favorite.user_id == fav.user_id, Favorite.policy_id == policy_id)
        .first()
    )
    if exists:
        # 프론트에서 처리하기 쉽게 메시지 유지
        raise HTTPException(status_code=400, detail="이미 찜한 정책입니다.")

    favorite = Favorite(user_id=fav.user_id, policy_id=policy_id)
    db.add(favorite)
    db.commit()
    db.refresh(favorite)

    if getattr(fav, "save_to_calendar", False):
        policy = db.query(Policy).filter(Policy.policy_id == policy_id).first()
        if policy and policy.start_date and policy.end_date:
            add_policy_to_calendar(db, fav.user_id, policy)

    return {
        "ok": True,
        "message": "정책을 찜했습니다." + (" (캘린더에도 저장됨)" if getattr(fav, "save_to_calendar", False) else ""),
        "policy_id": policy_id,
        "is_favorited": True,
    }

# ===== 찜 삭제 =====
# DELETE {policy_id}?user_id=...
@router.delete("/{policy_id}")
def remove_favorite(
    policy_id: str = Path(..., description="삭제할 정책 ID"),  # ← 문자열로
    user_id: int = Query(..., description="사용자 ID"),
    db: Session = Depends(get_db),
):
    policy_id = str(policy_id)
    favorite = (
        db.query(Favorite)
        .filter(Favorite.user_id == user_id, Favorite.policy_id == policy_id)
        .first()
    )
    if not favorite:
        raise HTTPException(status_code=404, detail="찜 기록이 없습니다.")

    db.delete(favorite)
    db.commit()

    delete_policy_from_calendar(db, user_id, policy_id)

    return {
        "ok": True,
        "message": "찜 목록에서 삭제했고, 캘린더 일정도 함께 삭제했습니다.",
        "policy_id": policy_id,
        "is_favorited": False,
    }

# ===== 내가 찜한 정책 ID 목록 =====
@router.get("/ids", response_model=List[str])
def get_favorite_ids(user_id: int = Query(...), db: Session = Depends(get_db)):
    rows = db.query(Favorite.policy_id).filter(Favorite.user_id == user_id).all()
    return [str(pid) for (pid,) in rows]

# ===== 내가 찜한 정책 목록 (페이지네이션) =====
@router.get("/{user_id}", response_model=FavoriteListOut)
def get_user_favorites(
    user_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(6, ge=1),
    db: Session = Depends(get_db),
):
    offset = (page - 1) * limit

    base = (
        db.query(Policy)
        .join(Favorite, Favorite.policy_id == Policy.policy_id)
        .join(Category, Category.category_id == Policy.category_id, isouter=True)
        .filter(Favorite.user_id == user_id)
    )

    total = base.count()
    rows = (
        base
        .order_by(Favorite.save_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    items = [
        FavoritePolicyOut(
            policy_id=str(p.policy_id),
            title=p.title,
            description=p.description,
            category=p.category.main_category if getattr(p, "category", None) else "카테고리 없음",
            apply_url=p.apply_url,
        )
        for p in rows
    ]

    return {"items": items, "total": total}
