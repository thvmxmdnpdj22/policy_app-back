from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.users import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import (
    generate_response_with_policy,
    get_or_create_chat_session,
    save_chat_message,
)

router = APIRouter(prefix="/chat", tags=["Chatbot"])

@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    question = request.question
    user = None

    if getattr(request, "user_id", None):
        user = db.query(User).filter(User.user_id == request.user_id).first()

    session = None
    if user:
        session = get_or_create_chat_session(db, user.user_id)
        save_chat_message(db, session.session_id, "user", question)

    # ⬇️ 여기서 policies 안의 dict들이 반드시 policy_id를 포함하도록 해줘
    final_answer, policies = generate_response_with_policy(user, question, db)
    # 예: policies = [{"policy_id": "2025...", "title": "...", "description": "...", "category": [...], "apply_url": "..."}]

    if session:
        save_chat_message(db, session.session_id, "assistant", final_answer)

    return ChatResponse(
        answer=final_answer,
        policies=[
            {
                "policy_id": p.get("policy_id"),          # ← 추가
                "title": p.get("title", ""),
                "description": p.get("description", ""),
                "category": p.get("category", ["미분류"]),
                "apply_url": p.get("apply_url", ""),
            }
            for p in policies
        ],
    )
