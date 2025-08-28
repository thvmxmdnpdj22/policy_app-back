# app/schemas/favorite.py
from pydantic import BaseModel

class FavoriteCreate(BaseModel):
    user_id: int
    policy_id: str
    save_to_calendar: bool = False  # 기본은 저장 안 함

class FavoritePolicyOut(BaseModel):
    policy_id: str
    title: str
    description: str
    category: str
    apply_url: str

    class Config:
        orm_mode = True