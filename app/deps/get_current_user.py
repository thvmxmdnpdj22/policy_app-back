# app/deps/get_current_user.py

from typing import Optional, Any
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from app.utils.jwt import verify_token

# Swagger 문서용. auto_error=False로 해야 헤더 없을 때도 우리 로직이 조종 가능.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

def _strip_bearer(v: str) -> str:
    v = v.strip()
    return v.split(" ", 1)[1] if v.lower().startswith("bearer ") else v

def _extract_token(request: Request, bearer_from_dep: Optional[str]) -> Optional[str]:
    # 1) OAuth2PasswordBearer 결과
    if bearer_from_dep:
        return _strip_bearer(bearer_from_dep)

    # 2) Authorization 헤더
    auth = request.headers.get("Authorization")
    if auth:
        return _strip_bearer(auth)

    # 3) 쿠키
    for key in ("access_token", "Authorization", "jwt"):
        val = request.cookies.get(key)
        if val:
            return _strip_bearer(str(val))
    return None

def _resolve_user_id(payload: dict[str, Any]) -> str:
    uid = payload.get("sub") or payload.get("user_id") or payload.get("id")
    if uid is None:
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")
    return str(uid)

def get_current_user(
    request: Request,
    bearer_token: Optional[str] = Depends(oauth2_scheme),
) -> str:
    # ✅ 1) 개발용 우회 헤더를 **최우선**으로 인정
    dev_uid = request.headers.get("X-Dev-User-Id")
    if dev_uid:
        return str(dev_uid)

    # ✅ 2) 토큰 추출/검증
    token = _extract_token(request, bearer_token)
    if not token:
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")

    payload = verify_token(token)
    if not payload or not isinstance(payload, dict):
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")

    return _resolve_user_id(payload)  # user_id (str)
