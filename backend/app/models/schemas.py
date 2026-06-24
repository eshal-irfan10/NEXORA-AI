from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: UUID
    username: str
    email: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[UUID] = None
    agent_type: str = Field(default="auto", pattern="^(auto|web|data_science|research)$")
    dataset_id: Optional[str] = Field(default=None, max_length=32)


class MessageOut(BaseModel):
    id: UUID
    role: str
    content: str
    agent_used: Optional[str] = None
    created_at: datetime


class ConversationOut(BaseModel):
    id: UUID
    title: str
    agent_type: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ConversationDetail(BaseModel):
    id: UUID
    title: str
    agent_type: str
    messages: List[MessageOut]
    created_at: datetime
    updated_at: datetime


class ProfileOut(BaseModel):
    id: UUID
    username: str
    email: str
    created_at: datetime
    total_conversations: int
    total_messages: int


class ImageRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=500)


class ImageResponse(BaseModel):
    url: str
    prompt: str


class ColumnInfo(BaseModel):
    name: str
    dtype: str


class DatasetOut(BaseModel):
    id: str
    filename: str


class DatasetUploadResponse(BaseModel):
    dataset_id: str
    filename: str
    rows: int
    column_count: int
    columns: List[ColumnInfo]
    preview: List[dict]


class ChartOut(BaseModel):
    title: str
    image_base64: str


class DatasetAnalysisResponse(BaseModel):
    dataset_id: str
    rows: int
    column_count: int
    duplicate_rows: int
    missing_total: int
    numeric_columns: List[str]
    report_markdown: str
    charts: List[ChartOut]
