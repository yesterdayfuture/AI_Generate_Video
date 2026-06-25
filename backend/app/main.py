"""
FastAPI 主应用入口 — 可通过 `python app/main.py` 或 `python -m app.main` 直接启动
"""
import sys
from pathlib import Path

# 将 backend 目录加入 sys.path，确保 `python app/main.py` 也能正确导入
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import asyncio
import json
import uvicorn

from app.core.config import settings
from app.core.database import init_db, get_session
from app.core.security import get_current_user_id, get_current_user_id_from_token
from app.models.task import GenerationTask, TaskLog

from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.scripts import router as scripts_router
from app.api.v1.generation import router as generation_router
from app.api.v1.workflows import router as workflows_router
from app.api.v1.workflow_runs import router as workflow_runs_router
from app.api.v1.admin import router as admin_router
from app.api.v1.models import router as models_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化数据库
    await init_db()
    # 初始化种子数据（默认管理员 + 模型 + 提示词模板）
    from app.core.seed import seed_database
    await seed_database()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(scripts_router, prefix="/api/v1")
app.include_router(generation_router, prefix="/api/v1")
app.include_router(workflows_router, prefix="/api/v1")
app.include_router(workflow_runs_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(models_router, prefix="/api/v1")


# ===== SSE 实时日志推送 =====

@app.get("/api/v1/tasks/{task_id}/stream")
async def stream_task_logs(
    task_id: int,
    token: str = None,
):
    """
    SSE 端点 - 实时推送任务日志和状态
    前端通过 EventSource 连接此端点获取实时更新
    EventSource 不支持自定义 Header，故通过 query param token 传递 JWT
    """
    user_id = get_current_user_id_from_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="无法验证凭据")
    async def event_generator():
        last_log_id = 0
        last_status = None
        last_progress = -1

        async with AsyncSessionLocal() as session:
            task = await session.get(GenerationTask, task_id)
            if not task or task.user_id != user_id:
                yield {"event": "error", "data": json.dumps({"message": "任务不存在"})}
                return

        while True:
            async with AsyncSessionLocal() as session:
                # 获取新日志
                result = await session.execute(
                    select(TaskLog)
                    .where(TaskLog.task_id == task_id, TaskLog.id > last_log_id)
                    .order_by(TaskLog.created_at)
                )
                new_logs = result.scalars().all()
                for log in new_logs:
                    yield {
                        "event": "log",
                        "data": json.dumps({
                            "level": log.level,
                            "message": log.message,
                            "created_at": log.created_at.isoformat(),
                        }),
                    }
                    last_log_id = log.id

                # 获取状态变化
                task = await session.get(GenerationTask, task_id)
                if task:
                    if task.status.value != last_status:
                        yield {
                            "event": "status",
                            "data": json.dumps({
                                "status": task.status.value,
                                "progress": task.progress,
                                "output_url": task.output_url,
                                "error_message": task.error_message,
                            }),
                        }
                        last_status = task.status.value

                    if task.progress != last_progress:
                        yield {
                            "event": "progress",
                            "data": json.dumps({"progress": task.progress}),
                        }
                        last_progress = task.progress

                    # 任务终态则关闭连接
                    if task.status.value in ("completed", "failed", "cancelled"):
                        yield {
                            "event": "complete",
                            "data": json.dumps({
                                "status": task.status.value,
                                "output_url": task.output_url,
                            }),
                        }
                        break

            await asyncio.sleep(1)

    from app.core.database import AsyncSessionLocal
    return EventSourceResponse(event_generator())


@app.get("/api/health")
async def health_check():
    """健康检查端点"""
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.VERSION}


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
