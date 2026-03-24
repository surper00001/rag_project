"""HR 相关 LLM 调用与 JSON 解析（含简单代码块剥离）。"""
from __future__ import annotations

import json
import re

from app.config import get_settings
from app.core.llm import chat_completion


def parse_json_object_from_llm(text: str) -> dict:
    """从模型回复中提取 JSON 对象（支持 ```json 围栏）。"""
    t = (text or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", t)
    if m:
        t = m.group(1).strip()
    return json.loads(t)


async def hr_llm_json(system: str, user: str) -> dict:
    """单次对话，返回解析后的 JSON 对象；未配置 LLM 时抛出明确错误由上层处理。"""
    settings = get_settings()
    if not settings.llm_api_key:
        raise RuntimeError("LLM_NOT_CONFIGURED")
    raw = await chat_completion(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        stream=False,
    )
    if not isinstance(raw, str):
        raw = str(raw)
    return parse_json_object_from_llm(raw)
