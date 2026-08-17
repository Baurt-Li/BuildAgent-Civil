"""汇总合成节点：整合各子 Agent 结果，输出最终答复。"""
from __future__ import annotations

from typing import Any

from langgraph.config import get_stream_writer

from app.graph.prompts import SYNTHESIZE_PROMPT


def make_synthesize_node(llm: Any):
    """返回汇总节点。sub_answers 为空时直接返回追问语，否则 LLM 汇总。"""

    chain = SYNTHESIZE_PROMPT | llm

    async def synthesize_node(state: dict) -> dict:
        writer = get_stream_writer()
        sub = state.get("sub_answers", {})
        follow_up = state.get("follow_up", "")

        writer({"type": "synthesize", "summary": "汇总各子 Agent 结果，生成最终答复"})

        if not sub:
            return {
                "final_answer": follow_up or "抱歉，未能处理您的请求。",
                "current_step": "完成",
            }

        text = "\n\n".join(f"【{key}】{value}" for key, value in sub.items())
        resp = await chain.ainvoke({"query": state.get("query", ""), "sub_answers": text})
        return {"final_answer": (resp.content or "").strip(), "current_step": "完成"}

    return synthesize_node
