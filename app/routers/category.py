# app/routers/category.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.category import Category

router = APIRouter(prefix="/category", tags=["category"])

#전체 카테고리 목록
@router.get("")
def get_all_category(db: Session = Depends(get_db)):
    category = db.query(Category).all()
    return [
        {
            "category_id": c.category_id,
            "main_category": c.main_category,
            "sub_category" : c.sub_category
        }
        for c in category
    ]
