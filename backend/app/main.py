import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routes.api import router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings.cache_clear()
    settings = get_settings()
    os.makedirs("./data", exist_ok=True)
    os.makedirs("./data/uploads", exist_ok=True)
    os.makedirs(settings.chroma_persist_dir, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    from app.config import use_openai
    from app.services.llm_provider import resolve_provider
    mode = resolve_provider()
    logger.info("Nexora AI backend started — DB ready — AI provider: %s", mode)
    yield
    await engine.dispose()


app = FastAPI(
    title="Nexora AI API",
    description="Multi-agent AI assistant powered by CrewAI and OpenAI",
    version="2.0.0",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
async def root():
    return {"status": "ok", "app": "Nexora AI", "tagline": "Your Intelligent Development Partner"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
