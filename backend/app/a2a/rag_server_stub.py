"""A2A RAG Server —— mock 桩（供同事交付真实 RAG 前独立联调）。

基于官方 a2a-sdk 1.x（protobuf 类型 + FastAPI 集成）的最小 A2A Server，
内置若干示例规范条文用于演示。同事实现真实 RAG 检索服务后，只需替换
MockRAGExecutor 的检索逻辑，对外暴露同样的 AgentCard，主系统无需改动
即可接入 —— 这正是 A2A 解耦的意义。

启动：cd backend && python -m app.a2a.rag_server_stub   （端口 9000）
"""
from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from a2a import types as T
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import (
    add_a2a_routes_to_fastapi,
    create_agent_card_routes,
    create_jsonrpc_routes,
    create_rest_routes,
)
from a2a.server.tasks import InMemoryTaskStore
from a2a.client.client_factory import PROTOCOL_VERSION_CURRENT, TransportProtocol

from app.core.config import settings

# ---- 示例规范条文（模拟检索结果，真实实现应替换为向量库检索）----
_MOCK_KNOWLEDGE: dict[str, str] = {
    "抗震": "《建筑抗震设计标准》GB/T 50011：一般地区抗震设防烈度为 6~8 度，"
           "多层框架结构房屋高度与抗震等级应符合规范要求；底部加强部位应加密箍筋。",
    "混凝土": "《混凝土结构设计标准》GB/T 50010：C30 混凝土轴心抗压强度设计值 fc=14.3 N/mm²，"
             "受拉钢筋锚固长度与混凝土强度等级和钢筋牌号相关，应满足最小锚固长度要求。",
    "钢筋": "《混凝土结构工程施工质量验收规范》GB 50204：钢筋进场应按规定抽取试件做力学性能检验，"
           "其质量必须符合有关标准规定；梁柱节点核心区箍筋间距应严格按图施工。",
    "防水": "《屋面工程质量验收规范》GB 50207：卷材防水层搭接宽度不应小于 80mm，"
           "上下层卷材不得相互垂直铺贴；卫生间等有防水要求的房间应进行蓄水试验。",
    "安全": "《建筑施工安全检查标准》JGJ 59：高处作业应系挂安全带，临边洞口应设防护栏杆，"
           "脚手架搭设应编制专项施工方案并经验收合格后使用。",
}


def _mock_search(query: str) -> str:
    for key, text in _MOCK_KNOWLEDGE.items():
        if key in query:
            return f"检索到相关规范（示例）：{text}"
    return (
        "已接收检索请求。当前为 RAG mock 桩，未命中示例条文。"
        f"（查询：「{query}」）接入真实检索服务后将返回对应规范条文。"
    )


class MockRAGExecutor(AgentExecutor):
    """模拟 RAG 检索的执行器：把用户查询映射为示例规范条文。"""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        query = context.get_user_input()
        answer = _mock_search(query or "")

        await event_queue.enqueue_event(
            T.TaskArtifactUpdateEvent(
                task_id=context.task_id,
                artifact=T.Artifact(parts=[T.Part(text=answer)]),
            )
        )
        await event_queue.enqueue_event(
            T.TaskStatusUpdateEvent(
                task_id=context.task_id,
                status=T.TaskStatus(state=T.TaskState.TASK_STATE_COMPLETED),
            )
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        """取消任务（mock 无需处理）。"""


def build_app() -> FastAPI:
    """构建 A2A FastAPI 应用（AgentCard + JSON-RPC + REST 路由）。"""
    skill = T.AgentSkill(
        id="construction-spec-search",
        name="规范条文检索",
        description="检索建筑工程规范、标准、图集条文（GB/JGJ 等）。",
        tags=["rag", "construction", "standard"],
    )
    card = T.AgentCard(
        name="ConstructionSpecRAGAgent",
        description="建筑规范检索 Agent，基于 RAG 返回相关规范条文。",
        version="1.0.0",
        capabilities=T.AgentCapabilities(streaming=True),
        skills=[skill],
        supported_interfaces=[
            T.AgentInterface(
                url=f"http://127.0.0.1:{settings.a2a_rag_stub_port}/jsonrpc",
                protocol_binding=TransportProtocol.JSONRPC,
                protocol_version=PROTOCOL_VERSION_CURRENT,
            )
        ],
    )
    handler = DefaultRequestHandler(
        agent_executor=MockRAGExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=card,
    )

    app = FastAPI(title="ConstructionSpecRAGAgent (stub)")
    add_a2a_routes_to_fastapi(
        app,
        agent_card_routes=create_agent_card_routes(card),
        jsonrpc_routes=create_jsonrpc_routes(handler, rpc_url="/jsonrpc"),
        rest_routes=create_rest_routes(handler),
    )
    return app


if __name__ == "__main__":
    uvicorn.run(build_app(), host="127.0.0.1", port=settings.a2a_rag_stub_port)
