from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_session
from app.core.security import get_current_user_id
from app.models.task import GenerationTask, TaskLog, TaskType, TaskStatus
from app.models.script import Script
from app.schemas.task import (
    GenerationTaskCreate, GenerationTaskResponse, TaskLogResponse, TaskListResponse,
)
from app.services.generation_service import submit_generation_task

router = APIRouter(prefix="/generation")


@router.post("/submit", response_model=GenerationTaskResponse, status_code=201)
async def submit_task(
    data: GenerationTaskCreate,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """提交生成任务到队列"""
    script = await session.get(Script, data.script_id)
    if not script or script.user_id != user_id:
        raise HTTPException(status_code=404, detail="脚本不存在")

    task = GenerationTask(
        user_id=user_id,
        script_id=data.script_id,
        task_type=data.task_type,
        model_name=data.model_name,
        model_version=data.model_version or "latest",
        params=data.params,
        status=TaskStatus.PENDING,
    )
    session.add(task)
    await session.flush()

    # 提交到 Celery
    await submit_generation_task(task)

    return task


@router.get("/", response_model=TaskListResponse)
async def list_tasks(
    page: int = 1,
    page_size: int = 20,
    status_filter: str = "",
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取任务列表"""
    offset = (page - 1) * page_size
    query = select(GenerationTask).where(GenerationTask.user_id == user_id)
    count_query = select(func.count(GenerationTask.id)).where(GenerationTask.user_id == user_id)

    if status_filter:
        query = query.where(GenerationTask.status == status_filter)
        count_query = count_query.where(GenerationTask.status == status_filter)

    query = query.order_by(GenerationTask.created_at.desc()).offset(offset).limit(page_size)
    result = await session.execute(query)
    items = result.scalars().all()
    total_result = await session.execute(count_query)
    total = total_result.scalar()
    return TaskListResponse(total=total, items=items)


@router.get("/{task_id}", response_model=GenerationTaskResponse)
async def get_task(
    task_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取任务详情"""
    task = await session.get(GenerationTask, task_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.get("/{task_id}/logs", response_model=list[TaskLogResponse])
async def get_task_logs(
    task_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取任务执行日志"""
    task = await session.get(GenerationTask, task_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="任务不存在")

    result = await session.execute(
        select(TaskLog).where(TaskLog.task_id == task_id).order_by(TaskLog.created_at)
    )
    return result.scalars().all()


@router.post("/{task_id}/cancel", response_model=GenerationTaskResponse)
async def cancel_task(
    task_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """取消任务"""
    task = await session.get(GenerationTask, task_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status not in (TaskStatus.PENDING, TaskStatus.PROCESSING):
        raise HTTPException(status_code=400, detail="只能取消待处理或处理中的任务")

    task.status = TaskStatus.CANCELLED
    await session.flush()
    return task


@router.post("/{task_id}/rerun", response_model=GenerationTaskResponse)
async def rerun_task(
    task_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """重新运行已完成/失败/已取消的任务"""
    task = await session.get(GenerationTask, task_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 重置任务状态，重新提交
    task.status = TaskStatus.PENDING
    task.progress = 0
    task.error_message = ""
    task.output_url = ""
    task.output_thumbnail = ""
    task.completed_at = None
    await session.flush()

    await submit_generation_task(task)

    return task


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """删除任务"""
    task = await session.get(GenerationTask, task_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 先删关联日志
    from sqlalchemy import delete
    await session.execute(delete(TaskLog).where(TaskLog.task_id == task_id))
    await session.delete(task)
    await session.flush()
    return None
