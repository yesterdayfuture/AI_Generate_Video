from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_session
from app.core.security import get_current_user_id
from app.models.workflow import Workflow
from app.schemas.workflow import (
    WorkflowSave, WorkflowUpdate, WorkflowResponse, WorkflowListResponse,
)

router = APIRouter(prefix="/workflows")


@router.post("/", response_model=WorkflowResponse, status_code=201)
async def save_workflow(
    data: WorkflowSave,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """保存工作流"""
    workflow = Workflow(
        user_id=user_id,
        name=data.name,
        description=data.description or "",
        flow_data=data.flow_data,
        is_public=data.is_public,
    )
    session.add(workflow)
    await session.flush()
    return workflow


@router.get("/", response_model=WorkflowListResponse)
async def list_workflows(
    page: int = 1,
    page_size: int = 20,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取我的工作流列表"""
    offset = (page - 1) * page_size
    result = await session.execute(
        select(Workflow)
        .where(Workflow.user_id == user_id)
        .order_by(Workflow.updated_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = result.scalars().all()
    total_result = await session.execute(
        select(func.count(Workflow.id)).where(Workflow.user_id == user_id)
    )
    total = total_result.scalar()
    return WorkflowListResponse(total=total, items=items)


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取工作流详情"""
    workflow = await session.get(Workflow, workflow_id)
    if not workflow or (workflow.user_id != user_id and not workflow.is_public):
        raise HTTPException(status_code=404, detail="工作流不存在")
    return workflow


@router.patch("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: int,
    data: WorkflowUpdate,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """更新工作流"""
    workflow = await session.get(Workflow, workflow_id)
    if not workflow or workflow.user_id != user_id:
        raise HTTPException(status_code=404, detail="工作流不存在")

    if data.name is not None:
        workflow.name = data.name
    if data.description is not None:
        workflow.description = data.description
    if data.flow_data is not None:
        workflow.flow_data = data.flow_data
    if data.is_public is not None:
        workflow.is_public = data.is_public

    await session.flush()
    return workflow


@router.delete("/{workflow_id}", status_code=204)
async def delete_workflow(
    workflow_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """删除工作流"""
    workflow = await session.get(Workflow, workflow_id)
    if not workflow or workflow.user_id != user_id:
        raise HTTPException(status_code=404, detail="工作流不存在")
    await session.delete(workflow)
