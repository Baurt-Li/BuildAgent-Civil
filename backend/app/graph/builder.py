"""LangGraph 图构建器。

图结构：
    START -> intent ->（条件路由）
        - 追问/无有效意图 -> synthesize
        - 多意图 -> 用 Send 并行 fan-out 到各子 Agent / RAG 节点
    各子节点 -> synthesize -> END

多意图并行是相较参考项目「串行 if/elif 遍历」的核心升级。
"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.agents.registry import AGENTS
from app.graph.nodes import (
    make_agent_node,
    make_intent_node,
    make_rag_node,
    make_synthesize_node,
)
from app.graph.state import GraphState
from app.mcp.client import mcp_client

# intent key -> 节点名（spec 特殊：路由到 A2A RAG 节点）
NODE_MAP: dict[str, str] = {a.key: a.key for a in AGENTS}
NODE_MAP["spec"] = "rag"


def route_after_intent(state: GraphState):
    """条件路由：追问则直达汇总；否则对每个有效意图并行 Send 到对应节点。"""
    intents = state.get("intents", [])
    follow_up = state.get("follow_up", "")

    valid = [i for i in intents if i in NODE_MAP]
    if follow_up or not valid:
        return "synthesize"

    return [Send(NODE_MAP[i], {"query": state.get("query", "")}) for i in valid]


def build_graph(llm: Any):
    """构建并编译 LangGraph。llm 由调用方（FastAPI lifespan）注入。"""
    builder = StateGraph(GraphState)

    # 意图识别
    builder.add_node("intent", make_intent_node(llm))

    # 各子 Agent（绑定本地工具 + MCP 工具）
    for spec in AGENTS:
        mcp_tools = mcp_client.tools_by_names(spec.mcp_tool_names)
        builder.add_node(spec.key, make_agent_node(spec, llm, mcp_tools))

    # RAG（A2A）
    builder.add_node("rag", make_rag_node())

    # 汇总
    builder.add_node("synthesize", make_synthesize_node(llm))

    # 连线
    builder.add_edge(START, "intent")
    builder.add_conditional_edges(
        "intent",
        route_after_intent,
        path_map=["synthesize"] + list(NODE_MAP.values()),
    )
    for node_name in NODE_MAP.values():
        builder.add_edge(node_name, "synthesize")
    builder.add_edge("synthesize", END)

    return builder.compile()
