"""子 Agent 节点：轻量 ReAct（工具调用）循环。

健壮性设计：LLM 与工具调用都带超时保险丝，任一环节挂起都会降级返回，
保证单个 Agent 节点永不永久阻塞整个图。
"""
from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.config import get_stream_writer

from app.agents.registry import AgentSpec
from app.core.logging import logger

MAX_ITERATIONS = 8
LLM_TIMEOUT = 90          # 单次 LLM 调用超时（秒）
TOOL_TIMEOUT = 25         # 单次工具调用超时（秒，MCP 会话失效时避免挂死）


async def _invoke_llm(llm_bound: Any, messages: list) -> AIMessage:
    """带超时地调用 LLM。超时返回一条提示性 AIMessage，避免阻塞。"""
    try:
        return await asyncio.wait_for(llm_bound.ainvoke(messages), timeout=LLM_TIMEOUT)
    except asyncio.TimeoutError:
        logger.warning(f"LLM 调用超时（>{LLM_TIMEOUT}s），降级返回。")
        return AIMessage(content="抱歉，本次模型响应超时，请基于已有信息简要回答，或提示用户稍后重试。")
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"LLM 调用异常：{exc}")
        return AIMessage(content=f"模型调用出现异常（{exc}），请基于已有信息简要回答。")


async def _invoke_tool(tool: Any, args: dict) -> str:
    """带超时地调用工具（本地同步工具或 MCP 异步工具）。"""
    try:
        result = await asyncio.wait_for(tool.ainvoke(args), timeout=TOOL_TIMEOUT)
        return str(result)
    except asyncio.TimeoutError:
        logger.warning(f"工具 {tool.name} 调用超时（>{TOOL_TIMEOUT}s），降级返回。")
        return f"工具「{tool.name}」调用超时，数据服务可能暂不可用；请基于已有知识回答，并提示用户数据服务暂不可用。"
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"工具 {tool.name} 调用失败：{exc}")
        return f"工具调用失败：{exc}"


async def run_reasoning_agent(
    llm: Any,
    tools: list,
    system_prompt: str,
    query: str,
    emit: Callable[[dict], None] | None = None,
) -> str:
    """通用的 ReAct 循环：绑定工具 -> 调用 LLM -> 执行工具 -> 回填结果。

    emit 用于向图外推送过程事件（工具调用 trace），供前端百叶窗展示。
    """
    tool_map = {t.name: t for t in tools}
    llm_bound = llm.bind_tools(tools) if tools else llm

    messages: list = [SystemMessage(content=system_prompt), HumanMessage(content=query)]

    for _ in range(MAX_ITERATIONS):
        ai = await _invoke_llm(llm_bound, messages)
        messages.append(ai)

        if not ai.tool_calls:
            return ai.content or ""

        for tc in ai.tool_calls:
            tool = tool_map.get(tc["name"])
            if tool is None:
                result = f"工具「{tc['name']}」不存在"
            else:
                if emit is not None:
                    emit(
                        {
                            "type": "tool_call",
                            "tool": tc["name"],
                            "args": tc["args"],
                            "status": "running",
                        }
                    )
                result = await _invoke_tool(tool, tc["args"])
                if emit is not None:
                    emit(
                        {
                            "type": "tool_call",
                            "tool": tc["name"],
                            "args": tc["args"],
                            "result": result,
                            "status": "done",
                        }
                    )
            messages.append(ToolMessage(content=result, tool_call_id=tc["id"]))

    # 超过最大迭代次数，返回最后一条 AI 文本内容
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            return msg.content
    return ""


def make_agent_node(spec: AgentSpec, llm: Any, mcp_tools: list):
    """根据 AgentSpec 构造节点：绑定本地工具 + MCP 工具。"""

    tools = list(spec.local_tools) + list(mcp_tools)

    async def agent_node(state: dict) -> dict:
        writer = get_stream_writer()
        query = state.get("query", "")
        tool_names = [t.name for t in tools]
        logger.info(f"[{spec.name}] 开始处理，工具：{tool_names}")

        writer(
            {
                "type": "agent_start",
                "agent": spec.name,
                "tools": tool_names,
                "summary": f"{spec.name}：{spec.description}",
            }
        )

        def emit(ev: dict) -> None:
            ev["agent"] = spec.name
            writer(ev)

        answer = await run_reasoning_agent(llm, tools, spec.system_prompt, query, emit=emit)

        writer({"type": "agent_end", "agent": spec.name})
        return {
            "sub_answers": {spec.key: answer},
            "current_step": f"{spec.name}完成",
        }

    return agent_node
