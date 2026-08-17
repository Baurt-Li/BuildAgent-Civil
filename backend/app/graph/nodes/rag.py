"""RAG 节点：通过 A2A 调用同事负责的规范检索 Agent。"""
from __future__ import annotations

from langgraph.config import get_stream_writer

from app.a2a.rag_client import query_rag
from app.core.logging import logger


def make_rag_node():
    """返回 RAG 节点。规范检索完全走 A2A，与本系统解耦。"""

    async def rag_node(state: dict) -> dict:
        writer = get_stream_writer()
        query = state.get("query", "")
        logger.info(f"[规范检索] 经 A2A 调用 RAG：{query}")
        writer({"type": "rag_start", "query": query})
        answer = await query_rag(query)
        writer({"type": "rag_end", "result": answer})
        return {
            "sub_answers": {"spec": answer},
            "current_step": "规范检索完成",
        }

    return rag_node
