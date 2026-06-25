from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_session
from app.core.security import get_current_user_id, get_password_hash
from app.models.user import User, UserRole
from app.models.model_info import ModelInfo, PromptTemplate
from app.models.task import GenerationTask
from app.schemas.model_info import (
    ModelInfoCreate, ModelInfoUpdate, ModelInfoResponse,
    PromptTemplateCreate, PromptTemplateUpdate, PromptTemplateResponse,
)
from app.models.task import TaskStatus

# 管理员权限检查
async def require_admin(user_id: int = Depends(get_current_user_id), session: AsyncSession = Depends(get_session)):
    user = await session.get(User, user_id)
    if not user or user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user

router = APIRouter(prefix="/admin")


# ===== 模型管理（完整 CRUD） =====
@router.post("/models", response_model=ModelInfoResponse, status_code=201)
async def create_model(data: ModelInfoCreate, session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    model = ModelInfo(**data.model_dump())
    session.add(model)
    await session.flush()
    return model


@router.get("/models", response_model=list[ModelInfoResponse])
async def list_models(session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    result = await session.execute(select(ModelInfo).order_by(ModelInfo.created_at.desc()))
    return result.scalars().all()


@router.get("/models/{model_id}", response_model=ModelInfoResponse)
async def get_model(model_id: int, session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    model = await session.get(ModelInfo, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    return model


@router.patch("/models/{model_id}", response_model=ModelInfoResponse)
async def update_model(
    model_id: int,
    data: ModelInfoUpdate,
    session: AsyncSession = Depends(get_session),
    _admin=Depends(require_admin),
):
    model = await session.get(ModelInfo, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(model, key, value)
    await session.flush()
    return model


@router.delete("/models/{model_id}", status_code=204)
async def delete_model(model_id: int, session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    model = await session.get(ModelInfo, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    await session.delete(model)


# ===== 提示词模板管理（管理员完整 CRUD） =====
@router.post("/prompts", response_model=PromptTemplateResponse, status_code=201)
async def admin_create_prompt(
    data: PromptTemplateCreate,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
    _admin=Depends(require_admin),
):
    prompt = PromptTemplate(user_id=user_id, **data.model_dump())
    session.add(prompt)
    await session.flush()
    return prompt


@router.get("/prompts", response_model=list[PromptTemplateResponse])
async def admin_list_prompts(session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    result = await session.execute(select(PromptTemplate).order_by(PromptTemplate.created_at.desc()))
    return result.scalars().all()


@router.get("/prompts/{prompt_id}", response_model=PromptTemplateResponse)
async def admin_get_prompt(prompt_id: int, session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    prompt = await session.get(PromptTemplate, prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词模板不存在")
    return prompt


@router.patch("/prompts/{prompt_id}", response_model=PromptTemplateResponse)
async def admin_update_prompt(
    prompt_id: int,
    data: PromptTemplateUpdate,
    session: AsyncSession = Depends(get_session),
    _admin=Depends(require_admin),
):
    prompt = await session.get(PromptTemplate, prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词模板不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(prompt, key, value)
    await session.flush()
    return prompt


@router.delete("/prompts/{prompt_id}", status_code=204)
async def admin_delete_prompt(prompt_id: int, session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    prompt = await session.get(PromptTemplate, prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词模板不存在")
    await session.delete(prompt)


# ===== 用户管理 =====

class AdminCreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    nickname: str = ""
    role: str = "user"
    is_active: bool = True


@router.post("/users", response_model=dict, status_code=201)
async def admin_create_user(
    data: AdminCreateUserRequest,
    session: AsyncSession = Depends(get_session),
    _admin=Depends(require_admin),
):
    """管理员创建新用户"""
    if await session.scalar(select(User).where(User.username == data.username)):
        raise HTTPException(status_code=400, detail="用户名已存在")
    if await session.scalar(select(User).where(User.email == data.email)):
        raise HTTPException(status_code=400, detail="邮箱已注册")
    if data.role not in ("user", "admin"):
        raise HTTPException(status_code=400, detail="无效的角色")

    user = User(
        username=data.username,
        email=data.email,
        hashed_password=get_password_hash(data.password),
        nickname=data.nickname or data.username,
        role=UserRole(data.role),
        is_active=data.is_active,
    )
    session.add(user)
    await session.flush()
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "nickname": user.nickname,
        "role": user.role.value,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat(),
    }


@router.get("/users", response_model=list[dict])
async def list_users(page: int = 1, page_size: int = 20, session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    offset = (page - 1) * page_size
    result = await session.execute(
        select(User).offset(offset).limit(page_size).order_by(User.created_at.desc())
    )
    users = result.scalars().all()
    return [
        {"id": u.id, "username": u.username, "email": u.email, "nickname": u.nickname,
         "role": u.role.value, "is_active": u.is_active, "created_at": u.created_at.isoformat()}
        for u in users
    ]


@router.patch("/users/{target_user_id}/toggle-active")
async def toggle_user_active(target_user_id: int, session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    user = await session.get(User, target_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    user.is_active = not user.is_active
    await session.flush()
    return {"id": user.id, "is_active": user.is_active}


class ChangeRoleRequest(BaseModel):
    role: str

@router.patch("/users/{target_user_id}/change-role")
async def change_user_role(
    target_user_id: int,
    data: ChangeRoleRequest,
    session: AsyncSession = Depends(get_session),
    _admin=Depends(require_admin),
):
    user = await session.get(User, target_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if data.role not in ("user", "admin"):
        raise HTTPException(status_code=400, detail="无效的角色")
    user.role = UserRole(data.role)
    await session.flush()
    return {"id": user.id, "role": user.role.value}


# ===== 系统监控 =====
@router.get("/stats")
async def get_system_stats(session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    """获取系统统计信息"""
    total_users = (await session.execute(select(func.count(User.id)))).scalar()
    total_tasks = (await session.execute(select(func.count(GenerationTask.id)))).scalar()
    completed_tasks = (await session.execute(
        select(func.count(GenerationTask.id)).where(GenerationTask.status == TaskStatus.COMPLETED)
    )).scalar()
    failed_tasks = (await session.execute(
        select(func.count(GenerationTask.id)).where(GenerationTask.status == TaskStatus.FAILED)
    )).scalar()
    processing_tasks = (await session.execute(
        select(func.count(GenerationTask.id)).where(GenerationTask.status == TaskStatus.PROCESSING)
    )).scalar()

    import psutil
    try:
        system_stats = {
            "cpu_percent": psutil.cpu_percent(),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage("/").percent,
        }
    except Exception:
        system_stats = {"cpu_percent": 0, "memory_percent": 0, "disk_percent": 0}
    return {
        "users": total_users,
        "tasks": {"total": total_tasks, "completed": completed_tasks, "failed": failed_tasks, "processing": processing_tasks},
        "system": system_stats,
    }


# ===== 任务审计 =====
@router.get("/tasks", response_model=list[dict])
async def list_all_tasks(page: int = 1, page_size: int = 20, session: AsyncSession = Depends(get_session), _admin=Depends(require_admin)):
    offset = (page - 1) * page_size
    result = await session.execute(
        select(GenerationTask).order_by(GenerationTask.created_at.desc()).offset(offset).limit(page_size)
    )
    tasks = result.scalars().all()
    return [
        {"id": t.id, "user_id": t.user_id, "task_type": t.task_type.value,
         "status": t.status.value, "model_name": t.model_name,
         "created_at": t.created_at.isoformat(), "completed_at": t.completed_at.isoformat() if t.completed_at else None}
        for t in tasks
    ]
