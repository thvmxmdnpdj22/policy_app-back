# ✅ FastAPI + Uvicorn용 Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 패키지 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 코드 복사
COPY . .

# 실행 (uvicorn으로 FastAPI 서버 실행)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
