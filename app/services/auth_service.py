from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.users import User
from app.utils.hashing import hash_password,verify_password
from app.schemas.auth import RegisterRequest, LoginRequest, UserResponse

#사용자가 입력한 정보를 DB에 저장하는 함수
def register_user(user_data: RegisterRequest, db: Session):
    hashed_pw = hash_password(user_data.password) # 비밀번호 해싱해서 저장
    user = User(
        email=user_data.email,
        password=hashed_pw,
        name=user_data.name,
        birth_date=user_data.birth_date,
        region_id=user_data.region_id,
        education_level=user_data.education_level,
        marital_status=user_data.marital_status,
        employment_status=user_data.employment_status,
        major_field=user_data.major_field,
        special_field=user_data.special_field,
        income_level=user_data.income_level
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


#이메일, 비밀번호를 DB에서 확인해서 로그인 처리
#일치하지 않으면 에러 발생
def login_user(request: LoginRequest, db: Session) -> User:
    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="존재하지 않는 사용자입니다.")
    if not verify_password(request.password, user.password):
        raise HTTPException(status_code=401, detail="비밀번호가 일치하지 않습니다.")
    return user