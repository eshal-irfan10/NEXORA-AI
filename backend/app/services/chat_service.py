import uuid
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.crew_orchestrator import AGENT_LABELS, run_crew, stream_openai_response
from app.config import use_openai
from app.models.db_models import Conversation, Message, User
from app.services.chroma_service import retrieve_context, store_memory
from app.services.local_ai import generate_local_response
from app.utils.security import hash_password, verify_password, create_access_token


def _title(msg: str) -> str:
    t = msg.strip()[:50]
    return t + "..." if len(msg.strip()) > 50 else t or "New Chat"


def _merge_dataset_context(user_id: str, context: str, dataset_id: str | None) -> str:
    if not dataset_id:
        return context
    try:
        from app.services.data_analysis import dataset_context_summary
        from app.services.dataset_store import get_dataset_path

        summary = dataset_context_summary(get_dataset_path(str(user_id), dataset_id))
        block = f"Uploaded dataset context:\n{summary}"
        return f"{block}\n\n{context}" if context else block
    except Exception:
        return context


async def register_user(db: AsyncSession, username: str, email: str, password: str) -> dict:
    existing = await db.execute(
        select(User).where((User.email == email) | (User.username == username))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email or username already exists")

    user = User(username=username, email=email, password_hash=hash_password(password))
    db.add(user)
    await db.flush()

    token = create_access_token(str(user.id))
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "username": user.username, "email": user.email, "created_at": user.created_at},
    }


async def login_user(db: AsyncSession, email: str, password: str) -> dict:
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(str(user.id))
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "username": user.username, "email": user.email, "created_at": user.created_at},
    }


async def get_profile(db: AsyncSession, user_id: uuid.UUID) -> dict:
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    conv_count = await db.scalar(
        select(func.count()).select_from(Conversation).where(Conversation.user_id == user_id)
    )
    msg_count = await db.scalar(
        select(func.count()).select_from(Message).join(Conversation).where(Conversation.user_id == user_id)
    )

    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "created_at": user.created_at,
        "total_conversations": conv_count or 0,
        "total_messages": msg_count or 0,
    }


async def list_conversations(db: AsyncSession, user_id: uuid.UUID) -> list:
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    convs = result.scalars().all()
    out = []
    for c in convs:
        count = await db.scalar(select(func.count()).select_from(Message).where(Message.conversation_id == c.id))
        out.append({
            "id": c.id,
            "title": c.title,
            "agent_type": c.agent_type,
            "created_at": c.created_at,
            "updated_at": c.updated_at,
            "message_count": count or 0,
        })
    return out


async def get_conversation(db: AsyncSession, user_id: uuid.UUID, conv_id: uuid.UUID) -> dict:
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conv_id, Conversation.user_id == user_id)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {
        "id": conv.id,
        "title": conv.title,
        "agent_type": conv.agent_type,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "agent_used": m.agent_used,
                "created_at": m.created_at,
            }
            for m in conv.messages
        ],
    }


async def delete_conversation(db: AsyncSession, user_id: uuid.UUID, conv_id: uuid.UUID):
    result = await db.execute(
        select(Conversation).where(Conversation.id == conv_id, Conversation.user_id == user_id)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.delete(conv)


async def process_chat(
    db: AsyncSession,
    user_id: uuid.UUID,
    message: str,
    conversation_id: uuid.UUID | None,
    agent_type: str,
    dataset_id: str | None = None,
) -> dict:
    context = _merge_dataset_context(str(user_id), retrieve_context(str(user_id), message), dataset_id)
    history = []

    conv = None
    if conversation_id:
        result = await db.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == conversation_id, Conversation.user_id == user_id)
        )
        conv = result.scalar_one_or_none()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        history = [{"role": m.role, "content": m.content} for m in conv.messages]

    try:
        from app.services.llm_provider import generate_llm, resolve_provider
        if resolve_provider() == "local":
            response_text, agent_label = await generate_local_response(message, agent_type, context)
        else:
            try:
                response_text, agent_label = await generate_llm(message, agent_type, context)
            except Exception as exc:
                from app.agents.crew_orchestrator import _should_fallback_local
                if not _should_fallback_local(exc):
                    raise
                response_text, agent_label = await generate_local_response(message, agent_type, context)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI processing failed: {exc}") from exc

    now = datetime.now(timezone.utc)

    if conv:
        db.add(Message(conversation_id=conv.id, role="user", content=message, created_at=now))
        ai_msg = Message(
            conversation_id=conv.id,
            role="assistant",
            content=response_text,
            agent_used=agent_label,
            created_at=now,
        )
        db.add(ai_msg)
        conv.updated_at = now
        await db.flush()
        conv_id = conv.id
        title = conv.title
    else:
        conv = Conversation(
            user_id=user_id,
            title=_title(message),
            agent_type=agent_type,
            created_at=now,
            updated_at=now,
        )
        db.add(conv)
        await db.flush()
        db.add(Message(conversation_id=conv.id, role="user", content=message, created_at=now))
        ai_msg = Message(
            conversation_id=conv.id,
            role="assistant",
            content=response_text,
            agent_used=agent_label,
            created_at=now,
        )
        db.add(ai_msg)
        conv_id = conv.id
        title = conv.title

    store_memory(str(user_id), f"Q: {message}\nA: {response_text}", {"conversation_id": str(conv_id)})

    return {
        "conversation_id": conv_id,
        "title": title,
        "agent_used": agent_label,
        "message": {"role": "user", "content": message, "created_at": now},
        "response": {"role": "assistant", "content": response_text, "agent_used": agent_label, "created_at": now},
    }


async def get_stream_generator(db, user_id, message, conversation_id, agent_type, dataset_id=None):
    from app.agents.crew_orchestrator import classify_query

    routed = classify_query(message) if agent_type == "auto" else agent_type
    agent_label = AGENT_LABELS.get(routed, AGENT_LABELS["auto"])
    yield {"type": "start", "agent": agent_label}

    context = _merge_dataset_context(str(user_id), retrieve_context(str(user_id), message), dataset_id)
    history = []
    conv = None

    if conversation_id:
        result = await db.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == conversation_id, Conversation.user_id == user_id)
        )
        conv = result.scalar_one_or_none()
        if conv:
            history = [{"role": m.role, "content": m.content} for m in conv.messages]

    full_response = ""
    try:
        async for token, label in stream_openai_response(message, agent_type, context, history):
            full_response += token
            agent_label = label
            yield {"type": "token", "content": token, "agent": label}
    except Exception as exc:
        yield {"type": "error", "content": str(exc)}
        return

    if not full_response.strip():
        yield {"type": "error", "content": "No response generated. Please try again."}
        return

    now = datetime.now(timezone.utc)

    if conv:
        db.add(Message(conversation_id=conv.id, role="user", content=message, created_at=now))
        db.add(Message(conversation_id=conv.id, role="assistant", content=full_response, agent_used=agent_label, created_at=now))
        conv.updated_at = now
        conv_id = conv.id
        title = conv.title
    else:
        conv = Conversation(user_id=user_id, title=_title(message), agent_type=agent_type, created_at=now, updated_at=now)
        db.add(conv)
        await db.flush()
        db.add(Message(conversation_id=conv.id, role="user", content=message, created_at=now))
        db.add(Message(conversation_id=conv.id, role="assistant", content=full_response, agent_used=agent_label, created_at=now))
        conv_id = conv.id
        title = conv.title

    await db.commit()
    store_memory(str(user_id), f"Q: {message}\nA: {full_response}", {"conversation_id": str(conv_id)})
    yield {"type": "done", "conversation_id": str(conv_id), "title": title, "agent": agent_label}
