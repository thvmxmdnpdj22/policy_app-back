# app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # ✅ 환경변수에서 DATABASE_URL 읽기
    DATABASE_URL: str = Field(..., alias="DATABASE_URL")

    OPENAI_API_KEY: str | None = Field(default=None, alias="OPENAI_API_KEY")
    CORS_ORIGINS: list[str] = Field(default=["http://localhost:5173"], alias="CORS_ORIGINS")

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",       # 정의 안 된 값 무시
        case_sensitive=False, # 대소문자 구분 X
    )

settings = Settings()
