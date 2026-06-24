import json
import uuid
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine, get_db, Base
from app.models.schemas import (
    ChatRequest,
    ConversationDetail,
    ConversationOut,
    DatasetAnalysisResponse,
    DatasetOut,
    DatasetUploadResponse,
    ImageRequest,
    ImageResponse,
    ProfileOut,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserOut,
)
from app.services import chat_service as svc
from app.services.data_analysis import analyze_dataset, dataset_preview
from app.services.dataset_store import delete_dataset, get_dataset_path, list_datasets, save_dataset
from app.services.image_service import generate_image_url
from app.utils.security import get_current_user_id

router = APIRouter()


@router.post("/register", response_model=TokenResponse)
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    return await svc.register_user(db, data.username, data.email, data.password)


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    return await svc.login_user(db, data.email, data.password)


@router.get("/profile", response_model=ProfileOut)
async def profile(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await svc.get_profile(db, uuid.UUID(user_id))


@router.get("/history")
async def history(user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    chats = await svc.list_conversations(db, uuid.UUID(user_id))
    return {"conversations": chats, "total": len(chats)}


@router.get("/chat/{conversation_id}", response_model=ConversationDetail)
async def get_chat(conversation_id: uuid.UUID, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await svc.get_conversation(db, uuid.UUID(user_id), conversation_id)


@router.delete("/chat/{conversation_id}")
async def delete_chat(conversation_id: uuid.UUID, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    await svc.delete_conversation(db, uuid.UUID(user_id), conversation_id)
    return {"message": "Deleted", "conversation_id": str(conversation_id)}


@router.post("/chat")
async def chat(data: ChatRequest, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    return await svc.process_chat(
        db, uuid.UUID(user_id), data.message, data.conversation_id, data.agent_type, data.dataset_id
    )


@router.post("/chat/stream")
async def chat_stream(data: ChatRequest, user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    async def event_stream():
        yield ": connected\n\n"
        async for event in svc.get_stream_generator(
            db, uuid.UUID(user_id), data.message, data.conversation_id, data.agent_type, data.dataset_id
        ):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/image/generate", response_model=ImageResponse)
async def generate_image(data: ImageRequest, user_id: str = Depends(get_current_user_id)):
    url = generate_image_url(data.prompt)
    return {"url": url, "prompt": data.prompt}


@router.get("/data/datasets", response_model=list[DatasetOut])
async def data_list(user_id: str = Depends(get_current_user_id)):
    return list_datasets(user_id)


@router.post("/data/upload", response_model=DatasetUploadResponse)
async def data_upload(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
):
    content = await file.read()
    try:
        entry = save_dataset(user_id, file.filename or "dataset.csv", content)
        preview = dataset_preview(get_dataset_path(user_id, entry["id"]))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read CSV: {exc}") from exc

    return {
        "dataset_id": entry["id"],
        "filename": entry["filename"],
        **preview,
    }


@router.post("/data/analyze/{dataset_id}", response_model=DatasetAnalysisResponse)
async def data_analyze(dataset_id: str, user_id: str = Depends(get_current_user_id)):
    try:
        path = get_dataset_path(user_id, dataset_id)
        result = analyze_dataset(path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Analysis failed: {exc}") from exc

    return {"dataset_id": dataset_id, **result}


@router.delete("/data/datasets/{dataset_id}")
async def data_delete(dataset_id: str, user_id: str = Depends(get_current_user_id)):
    try:
        delete_dataset(user_id, dataset_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"message": "Deleted", "dataset_id": dataset_id}
