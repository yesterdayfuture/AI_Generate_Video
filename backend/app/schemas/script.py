from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.script import ScriptStatus


class ScriptCreate(BaseModel):
    title: str = "未命名脚本"
    original_text: str = Field(..., min_length=1)
    target_modality: str = "image"
    prompt_template_id: Optional[int] = None


class ScriptPolish(BaseModel):
    script_id: int
    model_id: Optional[int] = None
    prompt_template_id: Optional[int] = None


class ScriptResponse(BaseModel):
    id: int
    user_id: int
    title: str
    original_text: str
    polished_text: str
    status: ScriptStatus
    target_modality: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScriptListResponse(BaseModel):
    total: int
    items: List[ScriptResponse]
