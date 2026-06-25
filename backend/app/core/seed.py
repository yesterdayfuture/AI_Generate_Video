"""
种子数据 - 启动时自动创建默认管理员账户
"""
import logging
from sqlalchemy import select

from app.core.security import get_password_hash
from app.core.database import AsyncSessionLocal
from app.models.user import User, UserRole

logger = logging.getLogger(__name__)

# 默认管理员账户
DEFAULT_ADMIN = {
    "username": "admin",
    "email": "admin@ai-gen.com",
    "password": "admin123",
    "nickname": "系统管理员",
}

# 默认 LLM 模型信息
DEFAULT_MODELS = [
    {
        "name": "deepseek-chat",
        "display_name": "DeepSeek Chat",
        "model_type": "llm",
        "version": "latest",
        "description": "DeepSeek 对话模型，用于脚本润色",
        "endpoint": "https://api.deepseek.com",
        "api_key": "",
        "default_params": '{"temperature": 0.7, "top_p": 0.9}',
    },
    {
        "name": "z-image",
        "display_name": "Z-Image (阿里)",
        "model_type": "image_gen",
        "version": "latest",
        "description": "阿里开源文生图模型，支持高分辨率和多种艺术风格",
        "endpoint": "https://api.openai.com/v1",
        "api_key": "",
        "default_params": '{"size": "1024x1024", "n": 1}',
    },
    {
        "name": "wan2.2",
        "display_name": "Wan 2.2 (阿里)",
        "model_type": "video_gen",
        "version": "latest",
        "description": "阿里开源文生视频模型，支持生成高质量连贯视频",
        "endpoint": "https://api.openai.com/v1",
        "api_key": "",
        "default_params": '{"duration": 5, "fps": 24}',
    },
]

# 预设提示词模板
DEFAULT_PROMPTS = [
    {
        "name": "导演脚本风格（通用）",
        "description": "将用户输入转化为专业的导演脚本，含镜头和视觉建议",
        "template_content": (
            "你是一位专业的影视导演。请将以下用户输入转化为一份专业的「导演脚本」。\n"
            "要求：\n"
            "1. 保留原始创意核心\n"
            "2. 补充镜头描述、景别、运镜方式\n"
            "3. 添加视觉风格建议（色调、光影、构图）\n"
            "4. 如果是视频脚本，添加分镜和时长建议\n"
            "5. 使用专业术语，但保持可读性\n\n"
            "用户输入：\n{user_input}\n\n请输出润色后的导演脚本："
        ),
        "model_type": "llm",
        "is_public": True,
    },
    {
        "name": "电影叙事风格",
        "description": "侧重电影级叙事和视觉表达，适合剧情类内容创作",
        "template_content": (
            "你是一位奥斯卡获奖导演。请将以下文本转化为电影级的分镜脚本。\n"
            "要求：\n"
            "1. 以故事板方式组织，每个镜头独立描述\n"
            "2. 包含特写/中景/远景的景别标注\n"
            "3. 描述灯光氛围（如：柔和的黄金时刻光/冷色调的蓝光）\n"
            "4. 添加情绪引导和节奏控制建议\n"
            "5. 给出开场和结尾的特殊处理建议\n\n"
            "用户输入：\n{user_input}\n\n请输出电影级导演脚本："
        ),
        "model_type": "llm",
        "is_public": True,
    },
    {
        "name": "广告短片风格",
        "description": "适合产品宣传和商业短片的快节奏脚本",
        "template_content": (
            "你是一位资深广告导演。请将以下内容转化为一支30秒广告短片的分镜脚本。\n"
            "要求：\n"
            "1. 控制时长在30秒以内，标注每个镜头的精确时长\n"
            "2. 开篇3秒内抓住注意力\n"
            "3. 强调视觉冲击力和品牌曝光\n"
            "4. 使用短句、有节奏感的描述\n"
            "5. 添加音效和BGM建议\n\n"
            "产品/内容描述：\n{user_input}\n\n请输出广告分镜脚本："
        ),
        "model_type": "llm",
        "is_public": True,
    },
]


async def seed_database():
    """初始化种子数据"""
    logger.info("正在检查并初始化种子数据...")

    async with AsyncSessionLocal() as session:
        # 创建默认管理员
        existing = await session.execute(
            select(User).where(User.username == DEFAULT_ADMIN["username"])
        )
        if not existing.scalar_one_or_none():
            admin_user = User(
                username=DEFAULT_ADMIN["username"],
                email=DEFAULT_ADMIN["email"],
                hashed_password=get_password_hash(DEFAULT_ADMIN["password"]),
                nickname=DEFAULT_ADMIN["nickname"],
                role=UserRole.ADMIN,
            )
            session.add(admin_user)
            await session.flush()
            admin_id = admin_user.id
            logger.info(f"默认管理员账户已创建: admin / {DEFAULT_ADMIN['password']}")
        else:
            logger.info("管理员账户已存在，跳过创建")
            admin_id = None

        # 创建默认模型信息
        from app.models.model_info import ModelInfo
        for model_data in DEFAULT_MODELS:
            existing_model = await session.execute(
                select(ModelInfo).where(ModelInfo.name == model_data["name"])
            )
            if not existing_model.scalar_one_or_none():
                session.add(ModelInfo(**model_data))

        # 创建预设提示词模板
        from app.models.model_info import PromptTemplate
        for prompt_data in DEFAULT_PROMPTS:
            existing_prompt = await session.execute(
                select(PromptTemplate).where(PromptTemplate.name == prompt_data["name"])
            )
            if not existing_prompt.scalar_one_or_none():
                # 关联到管理员用户（如果有）
                if admin_id:
                    session.add(PromptTemplate(user_id=admin_id, **prompt_data))
                else:
                    # 否则关联到第一个用户
                    first_user = await session.execute(
                        select(User).limit(1)
                    )
                    first = first_user.scalar_one_or_none()
                    if first:
                        session.add(PromptTemplate(user_id=first.id, **prompt_data))

        await session.commit()
        logger.info("种子数据初始化完成")
