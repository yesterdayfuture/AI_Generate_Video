from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class WorkflowRun(Base):
    """工作流执行结果记录"""
    __tablename__ = "workflow_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(ForeignKey("workflows.id"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    # 执行状态: pending / running / completed / failed / cancelled
    status: Mapped[str] = mapped_column(String(20), default="pending")

    # 执行快照：节点和连接数据（运行时的 flow_data 副本）
    nodes_snapshot: Mapped[list] = mapped_column(JSONB, default=list)
    edges_snapshot: Mapped[list] = mapped_column(JSONB, default=list)

    # 每个节点的执行结果 { node_id: { status, output, error, started_at, finished_at } }
    node_results: Mapped[dict] = mapped_column(JSONB, default=dict)

    # 最终输出（结果输出节点的产出）
    final_output: Mapped[str] = mapped_column(Text, default="")
    output_type: Mapped[str] = mapped_column(String(20), default="")  # text / image / video

    # 执行日志（文本形式，便于查看）
    execution_log: Mapped[str] = mapped_column(Text, default="")

    # 错误信息
    error_message: Mapped[str] = mapped_column(Text, default="")

    # 执行耗时（秒）
    duration: Mapped[float] = mapped_column(default=0.0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    workflow = relationship("Workflow", back_populates="runs")
    user = relationship("User", back_populates="workflow_runs")
