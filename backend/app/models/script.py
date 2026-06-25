from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
import enum


def utcnow():
    return datetime.now(timezone.utc)


class ScriptStatus(str, enum.Enum):
    DRAFT = "draft"
    POLISHED = "polished"


class Script(Base):
    """用户脚本 - 存储原始输入和润色后的「导演脚本」"""
    __tablename__ = "scripts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), default="未命名脚本")
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    polished_text: Mapped[str] = mapped_column(Text, default="")
    prompt_template_id: Mapped[int] = mapped_column(ForeignKey("prompt_templates.id"), nullable=True)
    status: Mapped[ScriptStatus] = mapped_column(SAEnum(ScriptStatus), default=ScriptStatus.DRAFT)
    target_modality: Mapped[str] = mapped_column(String(20), default="image")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user = relationship("User", back_populates="scripts")
    prompt_template = relationship("PromptTemplate", back_populates="scripts")
    generation_tasks = relationship("GenerationTask", back_populates="script")
