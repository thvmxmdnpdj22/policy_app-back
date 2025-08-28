# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from datetime import datetime

from app.core.config import settings
from app.routers import auth, user, chat, policy, favorite, category, calendar, eligibility

API_PREFIX = "/api"

app = FastAPI(title="청년정책 시스템")

# CORS
# settings.CORS_ORIGINS 가 비어있으면 기본값으로 5173 로컬 허용
default_cors = ["http://localhost:5173", "http://127.0.0.1:5173"]
allow_origins = settings.CORS_ORIGINS or default_cors

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],   # PUT/DELETE/OPTIONS 포함
    allow_headers=["*"],
)

# ✅ 모든 라우터를 /api 밑으로 통일
# auth만 /api/auth, 나머지는 /api/<각 라우터 prefix 포함>
app.include_router(auth.router,       prefix=f"{API_PREFIX}/auth")
app.include_router(user.router,       prefix=API_PREFIX)     # /api + (router 내부 prefix="/users")
app.include_router(chat.router,       prefix=API_PREFIX)
app.include_router(policy.router,     prefix=API_PREFIX)
app.include_router(favorite.router,   prefix=API_PREFIX)
app.include_router(category.router,   prefix=API_PREFIX)
app.include_router(calendar.router,   prefix=API_PREFIX)
app.include_router(eligibility.router, prefix=API_PREFIX)

# 헬스체크 (프론트 연결 테스트용)
@app.get(f"{API_PREFIX}/health", tags=["health"])
def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}

# 루트는 문서로 리다이렉트
@app.get("/", include_in_schema=False)
async def redirect_to_docs():
    return RedirectResponse(url="/docs")
