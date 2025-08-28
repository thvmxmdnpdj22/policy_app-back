from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.schemas.auth import RegisterRequest, UserResponse, LoginRequest, PasswordResetRequest, TokenResponse  
from app.services.auth_service import register_user, login_user
from app.database import get_db
from app.models.users import User
from app.utils.hashing import hash_password
from app.utils.jwt import create_access_token
from app.services.region_service import find_region_by_parts

router = APIRouter()

#회원가입
# app/routers/auth.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.schemas.auth import RegisterRequest, UserResponse, LoginRequest, PasswordResetRequest, TokenResponse
from app.services.auth_service import register_user, login_user
from app.database import get_db
from app.models.users import User
from app.utils.hashing import hash_password
from app.utils.jwt import create_access_token
from app.services.region_service import find_region_by_parts

router = APIRouter()

def _norm_label(val: str | None) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    return s if s else None  # 빈문자열은 None으로

# 회원가입
@router.post("/register", response_model=UserResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    # 1) 지역 조회
    region = find_region_by_parts(db, payload.region1, payload.region2)
    if not region:
        raise HTTPException(status_code=400, detail="지역 정보를 찾을 수 없습니다.")

    # 2) 유저 생성 (숫자/라벨 분리 정규화)
    user = User(
        email=payload.email,
        password=hash_password(payload.password),
        name=_norm_label(payload.name) or payload.name,   # 이름도 안전하게
        birth_date=payload.birth_date,
        region_id=str(region.region_id),                  # Region FK가 String(5)이므로 str 보장
        education_level=_norm_label(payload.education_level),
        marital_status=_norm_label(payload.marital_status),
        employment_status=_norm_label(payload.employment_status),  # ✅ 라벨: int() 금지
        major_field=_norm_label(payload.major_field),
        special_field=_norm_label(payload.special_field),
        income_level=_norm_label(payload.income_level),    # 문자열 컬럼(String(100))이라 라벨/숫자 모두 수용
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    #응답 구성
    return UserResponse(
        user_id=user.user_id,
        email=user.email,
        name=user.name,
    )


#로그인
@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = login_user(request, db)
    token = create_access_token(data={"sub": str(user.user_id)})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user.user_id,
        "name": user.name
    }

#비밀번호 찾기
@router.put("/reset-password")
def reset_password(request: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.email == request.email,
        User.name == request.name
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="일치하는 사용자가 없습니다.")

    user.password = hash_password(request.new_password)
    db.commit()

    return {"ok": True, "message": "비밀번호가 성공적으로 변경되었습니다."}
