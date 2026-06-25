"""
工作流执行结果管理 API
- 列表 / 详情 / 删除
- 触发运行（同步执行整个流水线）
- 重新运行
"""
import asyncio
import time
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_session, AsyncSessionLocal
from app.core.security import get_current_user_id
from app.models.workflow import Workflow
from app.models.workflow_run import WorkflowRun
from app.models.model_info import ModelInfo
from app.models.script import Script, ScriptStatus
from app.models.task import GenerationTask, TaskType, TaskStatus
from app.services.llm_service import call_llm
from app.services.generation_service import submit_generation_task
from app.schemas.workflow_run import (
    WorkflowRunResponse, WorkflowRunListResponse, WorkflowRunCreate,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/workflow-runs")


def _utcnow():
    return datetime.now(timezone.utc)


def _get_node_config(node: dict) -> dict:
    """兼容前端保存的 params 和旧版 data.config 两种结构。"""
    params = node.get("params")
    if isinstance(params, dict) and params:
        return params
    config = node.get("data", {}).get("config", {})
    if isinstance(config, dict) and config:
        return config
    legacy = node.get("config", {})
    return legacy if isinstance(legacy, dict) else {}


async def _topological_sort(nodes: list, edges: list) -> list:
    """拓扑排序节点，返回执行顺序。存在环则抛异常。"""
    node_ids = {n["id"] for n in nodes}
    # 邻接表 + 入度
    adj = {nid: [] for nid in node_ids}
    indeg = {nid: 0 for nid in node_ids}
    for e in edges:
        src, tgt = e.get("source"), e.get("target")
        if src in node_ids and tgt in node_ids:
            adj[src].append(tgt)
            indeg[tgt] += 1

    # Kahn 算法
    queue = [nid for nid, d in indeg.items() if d == 0]
    order = []
    while queue:
        nid = queue.pop(0)
        order.append(nid)
        for nxt in adj[nid]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)

    if len(order) != len(node_ids):
        raise ValueError("工作流存在循环依赖，无法执行")
    return order


async def _execute_workflow(run_id: int):
    """实际执行工作流（后台任务）"""
    started_at = time.time()
    log_lines = []

    async with AsyncSessionLocal() as session:
        run = await session.get(WorkflowRun, run_id)
        if not run:
            return

        workflow = await session.get(Workflow, run.workflow_id)
        if not workflow:
            run.status = "failed"
            run.error_message = "工作流不存在"
            run.completed_at = _utcnow()
            await session.commit()
            return

        run.status = "running"
        await session.commit()

        nodes = run.nodes_snapshot or []
        edges = run.edges_snapshot or []
        node_map = {n["id"]: n for n in nodes}
        node_results = {}

        try:
            order = await _topological_sort(nodes, edges)
            log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] 拓扑排序完成: {' → '.join(map(str, order))}")

            # 上游输出缓存 { node_id: output_text }
            outputs = {}

            for node_id in order:
                node = node_map[node_id]
                ntype = node.get("type", "")
                cfg = _get_node_config(node)
                result = {"status": "running", "started_at": _utcnow().isoformat()}

                # 收集上游输入
                upstream_text = ""
                for e in edges:
                    if e.get("target") == node_id:
                        src_out = outputs.get(e.get("source"), "")
                        if src_out:
                            upstream_text += src_out + "\n"

                try:
                    if ntype == "text_input":
                        text = cfg.get("text", "")
                        outputs[node_id] = text
                        result["output"] = text
                        result["status"] = "completed"
                        log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 文本输入节点完成")

                    elif ntype == "llm_polish":
                        model_id = cfg.get("model_id")
                        prompt_id = cfg.get("prompt_id")
                        temperature = cfg.get("temperature", 0.7)

                        # 获取模型配置
                        model_name, endpoint, api_key = None, None, None
                        if model_id:
                            m = await session.get(ModelInfo, model_id)
                            if m and m.model_type == "llm":
                                model_name = m.name
                                endpoint = m.endpoint
                                api_key = m.api_key
                        if not model_name:
                            res = await session.execute(
                                select(ModelInfo).where(
                                    ModelInfo.model_type == "llm",
                                    ModelInfo.is_active == True,
                                ).limit(1)
                            )
                            m = res.scalar_one_or_none()
                            if m:
                                model_name = m.name
                                endpoint = m.endpoint
                                api_key = m.api_key

                        # 获取提示词模板
                        template = None
                        if prompt_id:
                            from app.models.model_info import PromptTemplate
                            pt = await session.get(PromptTemplate, prompt_id)
                            if pt:
                                template = pt.template_content

                        input_text = upstream_text or cfg.get("text", "")
                        if not input_text:
                            raise ValueError("LLM 润色节点无输入文本")

                        log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] 🤖 调用 LLM 润色: {model_name}")
                        polished = await call_llm(
                            input_text,
                            model=model_name,
                            template=template,
                            endpoint=endpoint,
                            api_key=api_key,
                        )
                        outputs[node_id] = polished
                        result["output"] = polished
                        result["status"] = "completed"
                        log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ LLM 润色完成")

                    elif ntype in ("image_gen", "video_gen"):
                        model_id = cfg.get("model_id")
                        # 获取模型
                        model_name = ""
                        if model_id:
                            m = await session.get(ModelInfo, model_id)
                            if m:
                                model_name = m.name
                        if not model_name:
                            mt = "image_gen" if ntype == "image_gen" else "video_gen"
                            res = await session.execute(
                                select(ModelInfo).where(
                                    ModelInfo.model_type == mt,
                                    ModelInfo.is_active == True,
                                ).limit(1)
                            )
                            m = res.scalar_one_or_none()
                            if m:
                                model_name = m.name

                        input_text = upstream_text or cfg.get("text", "")
                        if not input_text:
                            raise ValueError("生成节点无输入文本")

                        # 创建脚本
                        script = Script(
                            user_id=run.user_id,
                            title=f"工作流-{workflow.name}-{node_id}",
                            original_text=input_text,
                            polished_text=input_text,
                            target_modality="image" if ntype == "image_gen" else "video",
                            status=ScriptStatus.POLISHED,
                        )
                        session.add(script)
                        await session.flush()

                        # 创建生成任务
                        params = {}
                        if ntype == "image_gen":
                            params["size"] = cfg.get("size", "1024x1024")
                            params["n"] = cfg.get("count", 1)
                        else:
                            params["duration"] = cfg.get("duration", 5)

                        task_type = TaskType.IMAGE_GEN if ntype == "image_gen" else TaskType.VIDEO_GEN
                        gen_task = GenerationTask(
                            user_id=run.user_id,
                            script_id=script.id,
                            task_type=task_type,
                            model_name=model_name,
                            model_version="latest",
                            params=params,
                            status=TaskStatus.PENDING,
                        )
                        session.add(gen_task)
                        await session.flush()
                        await submit_generation_task(gen_task)
                        await session.commit()

                        log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] 🎬 提交{'图片' if ntype == 'image_gen' else '视频'}生成任务 #{gen_task.id}，等待完成...")

                        # 轮询等待任务完成（最长 5 分钟）
                        for _ in range(300):
                            await asyncio.sleep(1)
                            async with AsyncSessionLocal() as s2:
                                t = await s2.get(GenerationTask, gen_task.id)
                                if t and t.status.value in ("completed", "failed", "cancelled"):
                                    if t.status.value == "completed":
                                        outputs[node_id] = t.output_url
                                        result["output"] = t.output_url
                                        result["status"] = "completed"
                                        log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 生成任务 #{gen_task.id} 完成: {t.output_url}")
                                    else:
                                        raise ValueError(f"生成任务 {t.status.value}: {t.error_message}")
                                    break
                        else:
                            raise TimeoutError("生成任务超时（5 分钟）")

                    elif ntype == "output":
                        final = upstream_text or cfg.get("text", "")
                        outputs[node_id] = final
                        result["output"] = final
                        result["status"] = "completed"
                        run.final_output = final
                        # 推断输出类型
                        if final.startswith("http") and any(final.lower().endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".webp")):
                            run.output_type = "image"
                        elif final.startswith("http") and any(final.lower().endswith(ext) for ext in (".mp4", ".webm", ".mov")):
                            run.output_type = "video"
                        else:
                            run.output_type = "text"
                        log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 结果输出节点完成")

                except Exception as node_err:
                    result["status"] = "failed"
                    result["error"] = str(node_err)
                    log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ 节点 {node_id} 失败: {node_err}")
                    raise

                finally:
                    result["finished_at"] = _utcnow().isoformat()
                    node_results[node_id] = result

                    # 更新数据库
                    run.node_results = dict(node_results)
                    run.execution_log = "\n".join(log_lines)
                    await session.commit()

            run.status = "completed"
            run.completed_at = _utcnow()
            run.duration = time.time() - started_at
            run.execution_log = "\n".join(log_lines)
            await session.commit()

        except Exception as e:
            run.status = "failed"
            run.error_message = str(e)
            run.completed_at = _utcnow()
            run.duration = time.time() - started_at
            run.execution_log = "\n".join(log_lines) + f"\n[{datetime.now().strftime('%H:%M:%S')}] ❌ 工作流执行失败: {e}"
            await session.commit()


# ===== API 端点 =====

@router.get("/", response_model=WorkflowRunListResponse)
async def list_workflow_runs(
    page: int = 1,
    page_size: int = 20,
    workflow_id: int = 0,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取工作流执行结果列表"""
    offset = (page - 1) * page_size
    query = select(WorkflowRun).where(WorkflowRun.user_id == user_id)
    count_query = select(func.count(WorkflowRun.id)).where(WorkflowRun.user_id == user_id)

    if workflow_id:
        query = query.where(WorkflowRun.workflow_id == workflow_id)
        count_query = count_query.where(WorkflowRun.workflow_id == workflow_id)

    query = query.order_by(WorkflowRun.created_at.desc()).offset(offset).limit(page_size)
    result = await session.execute(query)
    items = result.scalars().all()
    total_result = await session.execute(count_query)
    total = total_result.scalar()
    return WorkflowRunListResponse(total=total, items=items)


@router.get("/{run_id}", response_model=WorkflowRunResponse)
async def get_workflow_run(
    run_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """获取工作流执行结果详情"""
    run = await session.get(WorkflowRun, run_id)
    if not run or run.user_id != user_id:
        raise HTTPException(status_code=404, detail="执行记录不存在")
    return run


@router.post("/", response_model=WorkflowRunResponse, status_code=201)
async def create_workflow_run(
    data: WorkflowRunCreate,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """触发工作流运行（异步执行，立即返回 run 记录）"""
    # flow_data 必须包含 nodes 和 edges
    flow_data = data.flow_data or {}
    nodes = flow_data.get("nodes", [])
    edges = flow_data.get("edges", [])

    if not nodes:
        raise HTTPException(status_code=400, detail="工作流没有节点")

    # 查找关联的工作流（取第一个 text_input 节点所属的工作流，或新建临时记录）
    # 这里要求前端传入完整 flow_data，workflow_id 暂时用 0 表示临时运行
    # 但为了外键约束，我们需要一个 workflow_id。前端应先保存工作流再运行。
    raise HTTPException(
        status_code=400,
        detail="请使用 POST /workflow-runs/{workflow_id}/run 来触发已保存的工作流运行",
    )


@router.post("/{workflow_id}/run", response_model=WorkflowRunResponse, status_code=201)
async def run_workflow(
    workflow_id: int,
    data: WorkflowRunCreate = None,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """触发已保存的工作流运行"""
    workflow = await session.get(Workflow, workflow_id)
    if not workflow or workflow.user_id != user_id:
        raise HTTPException(status_code=404, detail="工作流不存在")

    # 使用传入的 flow_data 或工作流保存的 flow_data
    flow_data = (data.flow_data if data and data.flow_data else None) or workflow.flow_data or {}
    nodes = flow_data.get("nodes", [])
    edges = flow_data.get("edges", [])

    if not nodes:
        raise HTTPException(status_code=400, detail="工作流没有节点")

    # 创建运行记录
    run = WorkflowRun(
        workflow_id=workflow_id,
        user_id=user_id,
        status="pending",
        nodes_snapshot=nodes,
        edges_snapshot=edges,
        node_results={},
        final_output="",
        output_type="",
        execution_log="",
        error_message="",
    )
    session.add(run)
    await session.flush()
    run_id = run.id
    await session.commit()

    # 后台异步执行（不阻塞响应）
    asyncio.create_task(_execute_workflow(run_id))

    # 重新获取以返回最新状态
    run = await session.get(WorkflowRun, run_id)
    return run


@router.post("/{run_id}/rerun", response_model=WorkflowRunResponse)
async def rerun_workflow_run(
    run_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """重新执行某次工作流运行（基于其快照）"""
    old_run = await session.get(WorkflowRun, run_id)
    if not old_run or old_run.user_id != user_id:
        raise HTTPException(status_code=404, detail="执行记录不存在")

    # 创建新的运行记录，复用旧快照
    new_run = WorkflowRun(
        workflow_id=old_run.workflow_id,
        user_id=user_id,
        status="pending",
        nodes_snapshot=old_run.nodes_snapshot,
        edges_snapshot=old_run.edges_snapshot,
        node_results={},
        final_output="",
        output_type="",
        execution_log="",
        error_message="",
    )
    session.add(new_run)
    await session.flush()
    new_run_id = new_run.id
    await session.commit()

    asyncio.create_task(_execute_workflow(new_run_id))

    new_run = await session.get(WorkflowRun, new_run_id)
    return new_run


@router.delete("/{run_id}", status_code=204)
async def delete_workflow_run(
    run_id: int,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
):
    """删除工作流执行记录"""
    run = await session.get(WorkflowRun, run_id)
    if not run or run.user_id != user_id:
        raise HTTPException(status_code=404, detail="执行记录不存在")
    await session.delete(run)
    await session.flush()
    return None
