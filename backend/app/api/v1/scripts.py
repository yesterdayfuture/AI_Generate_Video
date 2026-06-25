from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_session, AsyncSessionLocal
from app.core.security import get_current_user_id
from app.models.script import Script, ScriptStatus
from app.models.model_info import PromptTemplate, ModelInfo
from app.schemas.script import ScriptCreate, ScriptPolish, ScriptResponse, ScriptListResponse
from app.services.llm_service import call_llm

router = APIRouter(prefix="/scripts")


@router.post("/", response_model=ScriptResponse, status_code=201)
async def create_script(
    data: ScriptCreate,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """创建脚本"""
    script = Script(
        user_id=user_id,
        title=data.title,
        original_text=data.original_text,
        target_modality=data.target_modality,
        prompt_template_id=data.prompt_template_id,
    )
    session.add(script)
    await session.flush()
    return script


@router.post("/polish", response_model=ScriptResponse)
async def polish_script(
    data: ScriptPolish,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """调用 LLM 润色脚本（同步执行，直接返回润色结果）"""
    script = await session.get(Script, data.script_id)
    if not script or script.user_id != user_id:
        raise HTTPException(status_code=404, detail="脚本不存在")

    if not script.original_text:
        raise HTTPException(status_code=400, detail="脚本内容为空")

    # 获取 Prompt 模板
    template = None
    if data.prompt_template_id:
        pt = await session.get(PromptTemplate, data.prompt_template_id)
        if pt:
            template = pt.template_content

    # 获取 LLM 模型（优先使用用户指定的，否则自动选择活跃的）
    if data.model_id:
        active_model = await session.get(ModelInfo, data.model_id)
        if not active_model or active_model.model_type != "llm":
            raise HTTPException(status_code=400, detail="无效的模型或模型类型不是 LLM")
    else:
        result = await session.execute(
            select(ModelInfo).where(
                ModelInfo.model_type == "llm",
                ModelInfo.is_active == True,
            ).limit(1)
        )
        active_model = result.scalar_one_or_none()
    model_name = active_model.name if active_model else None
    model_endpoint = active_model.endpoint if active_model else None
    model_api_key = active_model.api_key if active_model else None

    try:
        polished = await call_llm(
            script.original_text,
            model=model_name,
            template=template,
            endpoint=model_endpoint,
            api_key=model_api_key,
        )
        script.polished_text = polished
        script.status = ScriptStatus.POLISHED
        await session.flush()
        await session.refresh(script)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM 润色失败: {str(e)}")

    return script


@router.get("/", response_model=ScriptListResponse)
async def list_scripts(
    page: int = 1,
    page_size: int = 20,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取我的脚本列表"""
    offset = (page - 1) * page_size
    result = await session.execute(
        select(Script).where(Script.user_id == user_id).order_by(Script.updated_at.desc()).offset(offset).limit(page_size)
    )
    items = result.scalars().all()
    total_result = await session.execute(
        select(func.count(Script.id)).where(Script.user_id == user_id)
    )
    total = total_result.scalar()
    return ScriptListResponse(total=total, items=items)


@router.get("/{script_id}", response_model=ScriptResponse)
async def get_script(
    script_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取脚本详情"""
    script = await session.get(Script, script_id)
    if not script or script.user_id != user_id:
        raise HTTPException(status_code=404, detail="脚本不存在")
    return script


@router.delete("/{script_id}", status_code=204)
async def delete_script(
    script_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """删除脚本"""
    script = await session.get(Script, script_id)
    if not script or script.user_id != user_id:
        raise HTTPException(status_code=404, detail="脚本不存在")
    await session.delete(script)
