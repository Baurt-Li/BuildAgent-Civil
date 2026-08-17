"""A2A RAG 客户端 —— 调用同事负责的建筑规范检索 Agent。

协议：官方 A2A（a2a-sdk 1.x，protobuf 类型 + JSON-RPC）。
主系统与 RAG 服务通过 AgentCard + Message 交换，完全解耦。
RAG 服务 URL 由配置项 A2A_RAG_URL 指定。
"""
from __future__ import annotations

import uuid

import httpx
from a2a import types as T
from a2a.client import A2ACardResolver, ClientConfig, ClientFactory

from app.core.config import settings
from app.core.logging import logger


def _extract_text(resp: T.StreamResponse) -> str:
    """从 StreamResponse 的 payload 中提取文本片段。"""
    payload = resp.WhichOneof("payload")
    texts: list[str] = []

    def collect(parts) -> None:
        for part in parts:
            if part.WhichOneof("content") == "text":
                texts.append(part.text)

    if payload == "artifact_update":
        collect(resp.artifact_update.artifact.parts)
    elif payload == "task":
        for art in resp.task.artifacts:
            collect(art.parts)
    elif payload == "message":
        collect(resp.message.parts)

    return "".join(texts)


async def query_rag(query: str) -> str:
    """向 RAG Agent 发起检索请求，返回检索到的规范/条文文本。"""
    try:
        async with httpx.AsyncClient(timeout=60.0) as http:
            resolver = A2ACardResolver(http, base_url=settings.a2a_rag_url)
            card = await resolver.get_agent_card()

            factory = ClientFactory(ClientConfig(httpx_client=http, streaming=True))
            client = factory.create(card)

            msg = T.Message(
                role=T.Role.ROLE_USER,
                parts=[T.Part(text=query)],
                message_id=uuid.uuid4().hex,
            )
            request = T.SendMessageRequest(message=msg)

            chunks: list[str] = []
            async for resp in client.send_message(request):
                chunks.append(_extract_text(resp))

            text = "".join(chunks)
            return text or "规范检索节点未返回有效内容。"
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"A2A RAG 调用失败（{settings.a2a_rag_url}）：{exc}")
        return "规范检索节点暂不可用，请稍后重试，或联系检索服务负责人。"
