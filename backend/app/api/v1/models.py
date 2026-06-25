"""
模型信息和提示词模板管理 API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_session
from app.core.security import get_current_user_id
from app.models.model_info import ModelInfo, PromptTemplate
from app.schemas.model_info import (
    ModelInfoCreate, ModelInfoUpdate, ModelInfoResponse,
    PromptTemplateCreate, PromptTemplateUpdate, PromptTemplateResponse,
)

router = APIRouter(prefix="/models-info")


# ===== 模型信息（所有用户可读） =====
@router.get("/", response_model=list[ModelInfoResponse])
async def list_models(
    model_type: str = "",
    session: AsyncSession = Depends(get_session),
):
    """获取模型列表"""
    query = select(ModelInfo).where(ModelInfo.is_active == True)
    if model_type:
        query = query.where(ModelInfo.model_type == model_type)
    query = query.order_by(ModelInfo.created_at.desc())
    result = await session.execute(query)
    return result.scalars().all()


# ===== 提示词模板（用户完整 CRUD）—— 必须在 /{model_id} 之前，避免 "prompts" 被当成 model_id =====
@router.post("/prompts", response_model=PromptTemplateResponse, status_code=201)
async def create_prompt(
    data: PromptTemplateCreate,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """创建提示词模板"""
    prompt = PromptTemplate(user_id=user_id, **data.model_dump())
    session.add(prompt)
    await session.flush()
    return prompt


@router.get("/prompts", response_model=list[PromptTemplateResponse])
async def list_prompts(
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取我的提示词模板列表"""
    result = await session.execute(
        select(PromptTemplate)
        .where((PromptTemplate.user_id == user_id) | (PromptTemplate.is_public == True))
        .order_by(PromptTemplate.updated_at.desc())
    )
    return result.scalars().all()


@router.get("/prompts/{prompt_id}", response_model=PromptTemplateResponse)
async def get_prompt(
    prompt_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取单个提示词模板详情"""
    prompt = await session.get(PromptTemplate, prompt_id)
    if not prompt or (prompt.user_id != user_id and not prompt.is_public):
        raise HTTPException(status_code=404, detail="提示词模板不存在")
    return prompt


@router.patch("/prompts/{prompt_id}", response_model=PromptTemplateResponse)
async def update_prompt(
    prompt_id: int,
    data: PromptTemplateUpdate,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """更新提示词模板"""
    prompt = await session.get(PromptTemplate, prompt_id)
    if not prompt or prompt.user_id != user_id:
        raise HTTPException(status_code=404, detail="提示词模板不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(prompt, key, value)
    await session.flush()
    return prompt


@router.delete("/prompts/{prompt_id}", status_code=204)
async def delete_prompt(
    prompt_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """删除提示词模板"""
    prompt = await session.get(PromptTemplate, prompt_id)
    if not prompt or prompt.user_id != user_id:
        raise HTTPException(status_code=404, detail="提示词模板不存在")
    await session.delete(prompt)


# ===== 单个模型详情（必须在 prompts 路由之后，避免 "prompts" 被当成 model_id） =====
@router.get("/{model_id}", response_model=ModelInfoResponse)
async def get_model(
    model_id: int,
    session: AsyncSession = Depends(get_session),
):
    """获取单个模型详情"""
    model = await session.get(ModelInfo, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    return model
