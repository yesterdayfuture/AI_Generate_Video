"""
LLM 服务 - 基于 OpenAI 库统一调用各种模型
支持 OpenAI / DeepSeek / Ollama / 本地模型等任何兼容 OpenAI API 的服务
"""
import logging
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

from app.core.config import settings

# 默认 Prompt 模板：将用户输入转化为导演脚本风格
DEFAULT_POLISH_TEMPLATE = """你是一位专业的影视导演。请将以下用户输入转化为一份专业的「导演脚本」。
要求：
1. 保留原始创意核心
2. 补充镜头描述、景别、运镜方式
3. 添加视觉风格建议（色调、光影、构图）
4. 如果是视频脚本，添加分镜和时长建议
5. 使用专业术语，但保持可读性

用户输入：
{user_input}

请输出润色后的导演脚本："""


async def call_llm(
    prompt: str,
    model: str = None,
    template: str = None,
    endpoint: str = None,
    api_key: str = None,
) -> str:
    """
    调用 LLM 服务（基于 OpenAI 兼容 API）
    
    参数：
        prompt: 用户原始输入
        model: 模型名称
        template: 提示词模板（含 {user_input} 占位符）
        endpoint: API 端点 base_url（如 https://api.deepseek.com）
        api_key: API Key
    """
    model_name = model or settings.LLM_MODEL
    base_url = endpoint or settings.LLM_ENDPOINT
    key = api_key or "sk-placeholder"

    if template:
        formatted_prompt = template.replace("{user_input}", prompt)
    else:
        formatted_prompt = DEFAULT_POLISH_TEMPLATE.replace("{user_input}", prompt)

    client = AsyncOpenAI(
        api_key=key,
        base_url=base_url,
        timeout=120.0,
    )

    try:
        response = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "user", "content": formatted_prompt},
            ],
            temperature=0.7,
            top_p=0.9,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"LLM 调用失败: {e}")
        raise
