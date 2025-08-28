from pydantic import BaseModel

class CategoryBase(BaseModel):
    main_category: str

class Category(CategoryBase):
    category_id: int

    class Config:
        orm_mode = True
