# app/routers/user.py
from typing import Union, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from datetime import date, datetime

from app.database import get_db
from app.models.users import User
from app.schemas.user import UserResponse, UserUpdateRequest
from app.deps.get_current_user import get_current_user
from app.services.region_service import get_region_name_by_id
from app.services.label_service import map_education, map_major, map_employment_status

# ---- 비밀번호 해시: 프로젝트 함수 우선, 없으면 bcrypt/passlib/최후 PBKDF2 ----
def _build_hasher():
    try:
        from app.core.security import get_password_hash  # 프로젝트 표준
        return get_password_hash
    except Exception:
        pass
    try:
        from passlib.context import CryptContext
        _ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return lambda p: _ctx.hash(p)
    except Exception:
        pass
    try:
        import bcrypt
        return lambda p: bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()
    except Exception:
        pass
    # 최후: 간단 PBKDF2 (운영에서는 교체!)
    import hashlib, os, base64
    def _pbkdf2(p: str) -> str:
        salt = os.urandom(16)
        dk = hashlib.pbkdf2_hmac("sha256", p.encode(), salt, 100_000)
        return "pbkdf2$" + base64.b64encode(salt + dk).decode()
    return _pbkdf2

get_password_hash = _build_hasher()

router = APIRouter(prefix="/users", tags=["User"])

# ---------- 안전 유틸 ----------
def _resolve_user_id(current_user: Any) -> int:
    try:
        if isinstance(current_user, (int, str)):
            return int(current_user)
        if isinstance(current_user, dict):
            if "user_id" in current_user:
                return int(current_user["user_id"])
            if "id" in current_user:
                return int(current_user["id"])
        raise ValueError("Unsupported auth payload")
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid authentication payload") from e

def _to_opt_int(v) -> Optional[int]:
    if v is None:
        return None
    try:
        if isinstance(v, bool):
            return int(v)
        if isinstance(v, int):
            return v
        if isinstance(v, str) and v.strip() != "":
            return int(v)
    except Exception:
        return None
    return None

def _to_date_str(v) -> Optional[str]:
    """어떤 날짜라도 'YYYY-MM-DD' 문자열로."""
    if v is None:
        return None
    try:
        if isinstance(v, date) and not isinstance(v, datetime):
            return v.isoformat()
        if isinstance(v, datetime):
            return v.date().isoformat()
        if isinstance(v, str) and len(v) >= 10:
            return v[:10]
    except Exception:
        return None
    return None

def _safe_map_one(fn, value) -> Optional[str]:
    try:
        if value is None:
            return None
        res = fn(value)
        return None if res is None else str(res)
    except Exception:
        return None

def _safe_map_list(fn, value) -> Optional[List[str]]:
    try:
        if value is None:
            return None
        res = fn(value)
        if res is None:
            return None
        if isinstance(res, list):
            return [str(x) for x in res if x is not None]
        return [str(res)]
    except Exception:
        return None

def _user_to_response(db: Session, user: User) -> UserResponse:
    region_name = None
    try:
        rid = getattr(user, "region_id", None)
        if rid is not None:
            region_name = get_region_name_by_id(db, rid)
    except Exception:
        region_name = None

    edu = _to_opt_int(getattr(user, "education_level", None))
    mar = _to_opt_int(getattr(user, "marital_status", None))
    emp = _to_opt_int(getattr(user, "employment_status", None))
    maj = _to_opt_int(getattr(user, "major_field", None))
    spe = _to_opt_int(getattr(user, "special_field", None))
    inc = _to_opt_int(getattr(user, "income_level", None))

    birth_str = _to_date_str(getattr(user, "birth_date", None))

    edu_label = _safe_map_one(map_education, edu)
    major_label = _safe_map_one(map_major, maj)
    emp_labels = _safe_map_list(map_employment_status, emp)

    email_val = getattr(user, "email", None)
    if email_val is not None:
        email_val = str(email_val)

    return UserResponse(
        user_id=int(user.user_id),
        email=email_val,
        name=getattr(user, "name", None),
        birth_date=birth_str,
        region=region_name,
        education_level=edu,
        marital_status=mar,
        employment_status=emp,
        major_field=maj,
        special_field=spe,
        income_level=inc,
        education_level_label=edu_label,
        major_field_label=major_label,
        employment_status_label_list=emp_labels,
    )

# ---------- 엔드포인트 ----------
@router.get("/me", response_model=UserResponse)
def read_my_info(
    db: Session = Depends(get_db),
    current_user: Union[dict, int, str] = Depends(get_current_user),
):
    uid = _resolve_user_id(current_user)
    user = db.query(User).filter(User.user_id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_to_response(db, user)

@router.put("/me", response_model=UserResponse)
def update_my_info(
    update_data: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: Union[dict, int, str] = Depends(get_current_user),
):
    uid = _resolve_user_id(current_user)
    user = db.query(User).filter(User.user_id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # v2/v1 호환 dump
    try:
        payload = update_data.model_dump(exclude_unset=True)
    except AttributeError:
        payload = update_data.dict(exclude_unset=True)

    # ---- 프론트 별칭 → 실제 컬럼명 매핑 ----
    alias_map = {
        "education": "education_level",
        "marital": "marital_status",
        "jobStatus": "employment_status",
        "job_status": "employment_status",
        "major": "major_field",
        "specialty": "special_field",
        "incomeLevel": "income_level",
    }
    for k, v in list(payload.items()):
        if k in alias_map:
            dst = alias_map[k]
            if dst and dst not in payload:
                payload[dst] = v
            del payload[k]

    # 날짜 표준화
    if "birth_date" in payload:
        payload["birth_date"] = _to_date_str(payload["birth_date"])

    # 숫자형 코드 변환
    for key in ("region_id","education_level","marital_status","employment_status","major_field","special_field","income_level"):
        if key in payload:
            payload[key] = _to_opt_int(payload[key])

    # 비밀번호 해시 (hashed_password 컬럼을 우선 사용)
    if "password" in payload and payload["password"]:
        model_cols = {c.key for c in User.__table__.columns}
        hashed = get_password_hash(payload["password"])
        if "hashed_password" in model_cols:
            payload["hashed_password"] = hashed
            if "password" not in model_cols:
                del payload["password"]
        elif "password" in model_cols:
            payload["password"] = hashed
        else:
            del payload["password"]

    # None/빈값 제거
    clean_payload = {k: v for k, v in payload.items() if v is not None and v != ""}

    # 모델 실제 컬럼과 교집합만 업데이트
    model_cols = {c.key for c in User.__table__.columns}
    if "name" in clean_payload and "name" not in model_cols:
        if "full_name" in model_cols and "full_name" not in clean_payload:
            clean_payload["full_name"] = clean_payload.pop("name")
        elif "username" in model_cols and "username" not in clean_payload:
            clean_payload["username"] = clean_payload.pop("name")

    orm_payload = {k: v for k, v in clean_payload.items() if k in model_cols}
    ignored = [k for k in clean_payload.keys() if k not in model_cols]
    if ignored:
        print(f"[PUT /users/me] ignored(non-column) keys: {ignored}")

    rows = 0
    if orm_payload:
        rows = db.query(User).filter(User.user_id == uid).update(
            orm_payload, synchronize_session="fetch"
        )
        db.commit()
        print(f"[PUT /users/me] rows_updated={rows}, payload={orm_payload}")

    db.refresh(user)
    return _user_to_response(db, user)
