"""意图识别节点。"""
from __future__ import annotations

import json
import re
from typing import Any

from langgraph.config import get_stream_writer

from app.core.logging import logger
from app.graph.prompts import INTENT_PROMPT


def make_intent_node(llm: Any):
    """返回意图识别节点：LLM 输出 JSON -> {intents, follow_up}。"""

    chain = INTENT_PROMPT | llm

    async def intent_node(state: dict) -> dict:
        writer = get_stream_writer()
        query = state.get("query", "")
        raw = await chain.ainvoke({"query": query})
        text = (raw.content or "").strip()
        text = re.sub(r"^```json\s*|\s*```$", "", text).strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            logger.warning(f"意图识别 JSON 解析失败：{exc}，原文：{text}")
            intents, follow_up = [], "抱歉，我暂时没能理解您的问题，可以换个说法吗？"
        else:
            intents = data.get("intents", [])
            follow_up = data.get("follow_up", "")
            logger.info(f"意图识别：intents={intents}, follow_up={follow_up}")

        writer(
            {
                "type": "intent",
                "intents": intents,
                "follow_up": follow_up or "",
                "summary": "识别到意图：" + "、".join(intents) if intents else "未识别到明确意图，需要追问",
            }
        )
        return {"intents": intents, "follow_up": follow_up, "current_step": "意图识别完成"}

    return intent_node
