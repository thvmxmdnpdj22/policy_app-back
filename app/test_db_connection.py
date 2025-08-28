import os
from dotenv import load_dotenv
import psycopg2

load_dotenv()

print("📦 ENV 파일에서 읽은 DATABASE_URL:")
print(os.getenv("DATABASE_URL"))

DATABASE_URL = os.getenv("DATABASE_URL")

try:
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    cur.execute("SELECT version();")
    version = cur.fetchone()
    print("✅ DB 연결 성공!")

    try:
        print("PostgreSQL 버전:", version[0])
    except UnicodeDecodeError as decode_error:
        print("⚠️ 버전 출력 중 인코딩 오류 발생. 내용 생략:", decode_error)

    cur.close()
    conn.close()
except Exception as e:
    print("❌ DB 연결 실패:")
    print(e)
