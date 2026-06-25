"""
Celery 异步任务 - 基于 OpenAI 库调用图片/视频生成模型
"""
import asyncio
import base64
import json
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

from app.services.generation_service import celery_app
from app.models.task import GenerationTask, TaskLog, TaskStatus
from app.models.model_info import ModelInfo
# Celery prefork 子进程不继承 SQLAlchemy 注册表，须预导入所有含 relationship 的模型
from app.models.user import User
from app.models.script import Script
from app.models.workflow import Workflow
from app.models.workflow_run import WorkflowRun
from app.core.database import AsyncSessionLocal, engine
from app.services.storage_service import storage_service


# ========== 日志辅助 ==========

async def _add_task_log(task_id: int, message: str, level: str = "INFO"):
    async with AsyncSessionLocal() as session:
        log = TaskLog(task_id=task_id, level=level, message=message)
        session.add(log)
        await session.commit()


async def _update_task_status(task_id: int, status: TaskStatus, **kwargs):
    async with AsyncSessionLocal() as session:
        task = await session.get(GenerationTask, task_id)
        if task:
            task.status = status
            for key, value in kwargs.items():
                if hasattr(task, key):
                    # 防止 None 值违反数据库 NOT NULL 约束
                    safe_value = value
                    if value is None and isinstance(getattr(task, key), str):
                        safe_value = ""
                    setattr(task, key, safe_value)
            await session.commit()


# ========== 通用：从数据库读取模型配置 ==========

async def _get_model_config(task: GenerationTask) -> dict:
    """根据任务中的 model_name 从数据库读取模型配置（endpoint、api_key 等）"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            ModelInfo.__table__.select().where(
                ModelInfo.name == task.model_name,
                ModelInfo.is_active == True,
            ).limit(1)
        )
        row = result.first()
        if not row:
            logger.warning(f"未找到活跃模型: {task.model_name}，将使用默认端点")
            return {"endpoint": task.model_name, "api_key": "", "model": task.model_name}
        return {
            "endpoint": row.endpoint,
            "api_key": row.api_key or "",
            "model": row.name,
            "default_params": json.loads(row.default_params) if row.default_params else {},
        }


def _build_client(endpoint: str, api_key: str, timeout: float = 600.0) -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=api_key or "sk-placeholder",
        base_url=endpoint,
        timeout=timeout,
    )


# ========== 图片生成任务 ==========

@celery_app.task(bind=True, name="process_image_generation")
def process_image_generation(self, task_id: int):
    asyncio.run(_process_image_generation(task_id))


async def _process_image_generation(task_id: int):
    await engine.dispose()  # Celery prefork: 清空父进程遗留连接池
    await _add_task_log(task_id, "图片生成任务开始")
    await _update_task_status(task_id, TaskStatus.PROCESSING, progress=5)

    async with AsyncSessionLocal() as session:
        task = await session.get(GenerationTask, task_id)
        if not task:
            logger.error(f"任务 {task_id} 不存在")
            return
        script_id = task.script_id
        params = task.params or {}

    try:
        # 获取脚本内容
        async with AsyncSessionLocal() as session:
            script = await session.get(Script, script_id)
            prompt_text = script.polished_text or script.original_text

        # 从数据库读取模型配置
        config = await _get_model_config(task)
        endpoint = config["endpoint"]
        api_key = config["api_key"]
        model_name = config["model"]
        default_params = config.get("default_params", {})
        merged_params = {**default_params, **params}

        await _add_task_log(task_id, f"调用图片生成模型: {model_name} ({endpoint})")

        client = _build_client(endpoint, api_key, timeout=600.0)

        # 使用 OpenAI Images API（兼容 DALL-E 格式 / 大部分文生图 API）
        image_params = {"model": model_name, "prompt": prompt_text, "n": 1}
        if "size" in merged_params:
            image_params["size"] = merged_params.pop("size")
        if "quality" in merged_params:
            image_params["quality"] = merged_params.pop("quality")
        if "style" in merged_params:
            image_params["style"] = merged_params.pop("style")
        if "response_format" in merged_params:
            image_params["response_format"] = merged_params.pop("response_format")

        response = await client.images.generate(**image_params)

        # 解析返回：优先 url，其次 b64_json（需解码存 MinIO）
        output_url = ""
        if response.data:
            image = response.data[0]
            if image.url:
                output_url = image.url
            elif image.b64_json:
                img_bytes = base64.b64decode(image.b64_json)
                # 根据实际内容判断 MIME 类型
                content_type = "image/png" if img_bytes[:8] == b'\x89PNG\r\n\x1a\n' else "image/jpeg"
                output_url = storage_service.upload_bytes(img_bytes, content_type)
                await _add_task_log(task_id, f"b64_json 已解码并上传 MinIO: {output_url}")
            else:
                output_url = ""
        if not output_url:
            output_url = ""

        await _update_task_status(
            task_id, TaskStatus.COMPLETED,
            output_url=output_url,
            progress=100,
        )
        await _add_task_log(task_id, "图片生成完成")

    except Exception as e:
        logger.error(f"图片生成失败: {e}")
        await _add_task_log(task_id, f"错误: {str(e)}", "ERROR")
        await _update_task_status(task_id, TaskStatus.FAILED, error_message=str(e))


# ========== 视频生成任务 ==========

@celery_app.task(bind=True, name="process_video_generation")
def process_video_generation(self, task_id: int):
    asyncio.run(_process_video_generation(task_id))


async def _process_video_generation(task_id: int):
    await engine.dispose()  # Celery prefork: 清空父进程遗留连接池
    await _add_task_log(task_id, "视频生成任务开始")
    await _update_task_status(task_id, TaskStatus.PROCESSING, progress=5)

    async with AsyncSessionLocal() as session:
        task = await session.get(GenerationTask, task_id)
        if not task:
            logger.error(f"任务 {task_id} 不存在")
            return
        script_id = task.script_id
        params = task.params or {}

    try:
        async with AsyncSessionLocal() as session:
            script = await session.get(Script, script_id)
            prompt_text = script.polished_text or script.original_text

        await _add_task_log(task_id, "正在分析脚本生成分镜...")
        await _update_task_status(task_id, TaskStatus.PROCESSING, progress=15)

        # 从数据库读取模型配置
        config = await _get_model_config(task)
        endpoint = config["endpoint"]
        api_key = config["api_key"]
        model_name = config["model"]
        default_params = config.get("default_params", {})
        merged_params = {**default_params, **params}

        await _add_task_log(task_id, f"调用视频生成模型: {model_name} ({endpoint})")

        client = _build_client(endpoint, api_key, timeout=1800.0)

        # 视频生成：使用 OpenAI 兼容的 Chat Completions API 或自定义视频端点
        # 主流视频生成模型（如 CogVideoX、LTX-Video）多支持 Chat Completions 格式
        response = await client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt_text}],
            **{k: v for k, v in merged_params.items() if k not in ("messages", "model", "prompt")},
        )

        # 尝试从多种返回格式中提取视频 URL
        output_url = ""
        duration = 0.0
        if response.choices and response.choices[0].message.content:
            try:
                content = json.loads(response.choices[0].message.content)
                output_url = content.get("video_url", content.get("url", ""))
                duration = content.get("duration", 0.0)
            except (json.JSONDecodeError, AttributeError):
                output_url = response.choices[0].message.content

        await _update_task_status(
            task_id, TaskStatus.COMPLETED,
            output_url=output_url,
            duration=duration,
            progress=100,
        )
        await _add_task_log(task_id, "视频生成完成")

    except Exception as e:
        logger.error(f"视频生成失败: {e}")
        await _add_task_log(task_id, f"错误: {str(e)}", "ERROR")
        await _update_task_status(task_id, TaskStatus.FAILED, error_message=str(e))
