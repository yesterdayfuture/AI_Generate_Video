from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.task import TaskType, TaskStatus


class GenerationTaskCreate(BaseModel):
    script_id: int
    task_type: TaskType
    model_name: Optional[str] = ""
    model_version: Optional[str] = "latest"
    params: Dict[str, Any] = Field(default_factory=dict)


class GenerationTaskResponse(BaseModel):
    id: int
    user_id: int
    script_id: int
    task_type: TaskType
    status: TaskStatus
    model_name: str
    model_version: str
    params: dict
    output_url: str
    output_thumbnail: str
    duration: float
    file_size: int
    error_message: str
    progress: int
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class TaskLogResponse(BaseModel):
    id: int
    task_id: int
    level: str
    message: str
    created_at: datetime

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    total: int
    items: List[GenerationTaskResponse]
