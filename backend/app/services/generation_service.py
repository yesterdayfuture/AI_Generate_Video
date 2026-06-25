"""
生成服务 - 提交任务到 Celery 队列
"""
from celery import Celery
from app.core.config import settings
from app.models.task import GenerationTask, TaskStatus

celery_app = Celery(
    "ai_generate_video",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.services.celery_tasks"],  # 注册任务模块
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_soft_time_limit=1800,  # 30分钟超时
    task_time_limit=2100,
    worker_max_tasks_per_child=10,
)

# 配置队列
celery_app.conf.task_routes = {
    "process_image_generation": {"queue": "image_gen"},
    "process_video_generation": {"queue": "video_gen"},
}


async def submit_generation_task(task: GenerationTask):
    """将生成任务提交到 Celery 队列"""
    from app.services.celery_tasks import process_image_generation, process_video_generation

    if task.task_type.value == "image_gen":
        celery_task = process_image_generation.delay(task.id)
    else:
        celery_task = process_video_generation.delay(task.id)

    task.celery_task_id = celery_task.id
    # task 已经由调用方 add 到 session，这里只需要更新
