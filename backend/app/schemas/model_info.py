from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ModelInfoCreate(BaseModel):
    name: str
    display_name: str
    model_type: str  # llm / image_gen / video_gen
    version: str = "latest"
    description: str = ""
    endpoint: str
    api_key: str = ""
    is_active: bool = True
    default_params: str = "{}"


class ModelInfoUpdate(BaseModel):
    name: Optional[str] = None
    display_name: Optional[str] = None
    model_type: Optional[str] = None
    version: Optional[str] = None
    description: Optional[str] = None
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    is_active: Optional[bool] = None
    default_params: Optional[str] = None


class ModelInfoResponse(BaseModel):
    id: int
    name: str
    display_name: str
    model_type: str
    version: str
    description: str
    endpoint: str
    api_key: str
    is_active: bool
    default_params: str
    created_at: datetime

    class Config:
        from_attributes = True


class PromptTemplateCreate(BaseModel):
    name: str
    description: str = ""
    template_content: str
    model_type: str = "llm"
    is_public: bool = False


class PromptTemplateUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    template_content: Optional[str] = None
    model_type: Optional[str] = None
    is_public: Optional[bool] = None


class PromptTemplateResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: str
    template_content: str
    model_type: str
    is_public: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
