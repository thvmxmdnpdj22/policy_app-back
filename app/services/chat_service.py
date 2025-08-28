from typing import Tuple, List, Optional
import openai, re
from sqlalchemy.orm import Session
from datetime import datetime, date
from app.core.config import settings
from app.models.chat import ChatSession, ChatMessage
from app.models.users import User
from app.models.policy import Policy
from app.services.vector_search import search_similar_policies

openai.api_key = settings.OPENAI_API_KEY

def safe(value):
    return str(value) if value is not None and value != "" else "정보 없음"

def _display_name(user: Optional[User]) -> str:
    return f"{user.name}님" if user and getattr(user, "name", None) else "고객님"

def _build_user_info_block(user: Optional[User]) -> str:
    if not user:
        return "사용자 정보: (로그인 안 됨 / 인라인 프로필 없음)"
    return f"""
    사용자 정보:
    - 이름: {safe(user.name)}
    - 생년월일: {safe(user.birth_date)}
    - 거주지(지역코드): {safe(user.region_id)}
    - 학력: {safe(user.education_level)}
    - 혼인 여부: {safe(user.marital_status)}
    - 취업 상태: {safe(user.employment_status)}
    - 전공: {safe(user.major_field)}
    - 특화 분야: {safe(user.special_field)}
    - 연소득: {safe(user.income_level)}
    """.strip()

def _filter_live_policies(db: Session, items: List[dict]) -> List[dict]:
    """end_date 기준으로 마감되지 않은 정책만 남김(end_date NULL은 포함)."""
    if not items:
        return []
    ids = [p["policy_id"] for p in items]
    rows = (
        db.query(Policy.policy_id, Policy.end_date)
        .filter(Policy.policy_id.in_(ids))
        .all()
    )
    end_map = {pid: ed for pid, ed in rows}
    today = date.today()
    out: List[dict] = []
    for p in items:
        ed = end_map.get(p["policy_id"])
        if (ed is None) or (ed >= today):
            out.append(p)
    return out

def generate_prompt(user: Optional[User], question: str, policies: List[dict]) -> str:
    honorific = _display_name(user)

    # 후보 요약: 카테고리는 리스트로 들어오므로 표시용 문자열 생성
    lines: List[str] = []
    for p in policies:
        title = p.get("title", "")
        cat_str = ", ".join(p.get("category", []) or ["미분류"])
        desc_raw = p.get("description") or ""
        desc = desc_raw.replace("\n", " ")[:120]
        lines.append(f"- {title} [카테고리: {cat_str}] : {desc}...")
    policy_summaries = "\n".join(lines) if lines else "- (빈 목록)"

    # 사용자 정보는 '컨텍스트(출력 금지)' 블록으로만 제공
    user_info = _build_user_info_block(user)

    prompt = f"""
    당신은 청년 정책 추천 챗봇입니다.

    목표:
    - 아래 컨텍스트(출력 금지)와 정책 후보 목록을 참고하여 {honorific}에게 적합한 정책 3가지를 추천하세요.

    반드시 지킬 규칙:
    - 아래 [컨텍스트 — 출력 금지]의 내용을 **절대 그대로 출력하지 마세요**.
    - 출력에 '사용자 정보', '고려 조건' 같은 메타 문구를 포함하지 마세요.
    - 후보 목록에 있는 정책만 사용하세요(임의 생성 금지).
    - 마감된 정책은 포함하지 마세요. (이미 필터링됨)
    - 각 항목은 아래 **정확한 포맷**으로만 작성하세요.

    출력 포맷(정확히 지키기):
    1) 정책명: …
       요약: … (1~2문장)
       추천 이유: … (1~2문장)
    2) 정책명: …
       요약: …
       추천 이유: …
    3) 정책명: …
       요약: …
       추천 이유: …

    [컨텍스트 — 출력 금지]
    {user_info}

    [정책 후보 목록]
    {policy_summaries}

    [사용자 질문]
    {question}
    """.strip()
    return prompt

def generate_response_with_policy(user: Optional[User], question: str, db: Session) -> Tuple[str, List[dict]]:
    candidates = search_similar_policies(db, user, question, top_k=8, prefer_region=True)
    live_candidates = _filter_live_policies(db, candidates)[:3]

    prompt = generate_prompt(user, question, live_candidates)

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "당신은 청년 정책 추천 챗봇입니다."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )
        gpt_answer = response["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"❌ GPT 호출 실패: {e}")
        gpt_answer = "⚠️ 죄송합니다. 현재 정책 추천을 처리할 수 없습니다. 잠시 후 다시 시도해주세요."

    # ✅ 출력 정제: 사용자 정보/메타 문구 제거 + 호칭 보정
    honorific = _display_name(user)  # 예: '홍길동님' 또는 '고객님'
    gpt_answer = _sanitize_answer(gpt_answer, honorific)

    # ✅ 원하는 형식: 인트로 한 줄 붙이고, 바로 번호 목록
    intro = f"{honorific}에게 어울릴 만한 정책 3가지를 추천해드리겠습니다.\n\n"
    gpt_answer = intro + gpt_answer

    return gpt_answer, live_candidates

def _sanitize_answer(text: str, honorific: str) -> str:
    """모델 출력에서 사용자정보/메타 문구를 제거하고 호칭을 보정한다."""
    # '사용자 정보:' 블록 제거 (빈 줄까지)
    text = re.sub(r"(?s)^\s*사용자 정보:.*?(?:\n\s*\n|$)", "", text)
    # '고려 조건:' 블록 제거
    text = re.sub(r"(?s)^\s*고려 조건:.*?(?:\n\s*\n|$)", "", text)
    # 불필요한 머리말/마무리 멘트 간소화
    text = re.sub(r"^\s*알겠습니다[^\n]*\n+", "", text)
    # 첫 '고객님'을 회원 호칭으로 교체(게스트면 honorific이 '고객님'이라 변화 없음)
    text = text.replace("고객님", honorific, 1)
    return text.strip()

def get_or_create_chat_session(db: Session, user_id: int) -> ChatSession:
    session = db.query(ChatSession).filter_by(user_id=user_id).first()
    if not session:
        session = ChatSession(user_id=user_id)
        db.add(session)
        db.commit()
        db.refresh(session)
    return session

def save_chat_message(db: Session, session_id: int, sender: str, message_text: str):
    message = ChatMessage(
        session_id=session_id,
        sender=sender,
        message_text=message_text,
        timestamp=datetime.utcnow()
    )
    db.add(message)
    db.commit()
