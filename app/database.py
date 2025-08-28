# app/database.py
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
import re

# ----------------------------------------------------------------------
# 유틸: URL 마스킹/SSL 보장
# ----------------------------------------------------------------------
def _mask(url: str) -> str:
    try:
        return re.sub(r"://([^:]+):([^@]+)@", r"://\1:****@", url)
    except Exception:
        return url

def _ensure_sslmode(url: str) -> str:
    """
    Supabase(Postgres) 외부 접속은 SSL 필수.
    URL에 sslmode가 없으면 sslmode=require를 추가.
    """
    if not url:
        return url
    # supabase 호스트면 sslmode=require 보장
    if "supabase.co" in url and "sslmode=" not in url:
        p = urlparse(url)
        q = dict(parse_qsl(p.query))
        q.setdefault("sslmode", "require")
        return urlunparse(p._replace(query=urlencode(q)))
    return url

# ----------------------------------------------------------------------
# 설정
# ----------------------------------------------------------------------
# 예: postgresql+psycopg://postgres:<PW>@db.<project>.supabase.co:5432/postgres
DATABASE_URL = _ensure_sslmode(settings.DATABASE_URL)

# SQLAlchemy echo는 settings에서 제어 (없으면 False)
SQLALCHEMY_ECHO = bool(getattr(settings, "SQLALCHEMY_ECHO", False))

# ----------------------------------------------------------------------
# 엔진/세션/베이스 (단일 엔진만 생성!)
# ----------------------------------------------------------------------
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    future=True,
    echo=SQLALCHEMY_ECHO,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    future=True,
)

Base = declarative_base()

# ----------------------------------------------------------------------
# 의존성 주입용 세션
# ----------------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ----------------------------------------------------------------------
# 부트 로그 & 간단 연결 검사 (선택)
# ----------------------------------------------------------------------
try:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("[DB] Using:", _mask(DATABASE_URL))
except Exception as e:
    print("[DB] Connection failed:", repr(e))
