from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class WorkflowRunResponse(BaseModel):
    id: int
    workflow_id: int
    user_id: int
    status: str
    nodes_snapshot: List[Dict[str, Any]]
    edges_snapshot: List[Dict[str, Any]]
    node_results: Dict[str, Any]
    final_output: str
    output_type: str
    execution_log: str
    error_message: str
    duration: float
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class WorkflowRunListResponse(BaseModel):
    total: int
    items: List[WorkflowRunResponse]


class WorkflowRunCreate(BaseModel):
    """触发工作流运行"""
    flow_data: Optional[Dict[str, Any]] = None  # 可选：覆盖工作流保存时的 flow_data
