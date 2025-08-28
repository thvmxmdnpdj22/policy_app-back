from pydantic import BaseModel, EmailStr
from datetime import date
from typing import Optional

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    birth_date: date
    region1: str
    region2: str
    education_level: Optional[str] = None
    marital_status: Optional[str] = None
    employment_status: Optional[str] = None
    major_field: Optional[str] = None
    special_field: Optional[str] = None
    income_level: Optional[str] = None

class UserResponse(BaseModel):
    user_id: int
    email: EmailStr
    name: str

    class Config:
        from_attributes = True
        
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    name: str

class PasswordResetRequest(BaseModel):
    email: EmailStr
    name: str
    new_password: str