"""聊天接口：SSE 流式返回 LangGraph 执行过程与最终答案。

SSE 事件协议：
    event: step   data: {"step": "..."}                      —— 节点级进度文本
    event: trace  data: {"type": "intent|agent_start|tool_call|...", ...}
                                                             —— 结构化运行过程（前端百叶窗）
    event: final  data: {"answer": "..."}                    —— 最终汇总答案
    event: done   data: {"session_id": "..."}                —— 结束
"""
from __future__ import annotations

import json

from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

from app.core.logging import logger
from app.schemas.chat import ChatRequest

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
async def chat(req: ChatRequest, request: Request) -> EventSourceResponse:
    graph = request.app.state.graph
    store = request.app.state.session_store

    session_id = req.session_id or store.create()
    store.add(session_id, "user", req.message)

    async def event_stream():
        final_answer = ""
        try:
            # updates：节点返回的状态字段；custom：节点内 writer 写入的过程事件
            async for mode, chunk in graph.astream(
                {"query": req.message}, stream_mode=["updates", "custom"]
            ):
                if mode == "custom":
                    # 过程事件透传（intent / agent_start / tool_call / agent_end / rag_* / synthesize）
                    yield {
                        "event": "trace",
                        "data": json.dumps(chunk, ensure_ascii=False),
                    }
                    continue

                for _node, payload in chunk.items():
                    step = payload.get("current_step")
                    if step:
                        yield {
                            "event": "step",
                            "data": json.dumps({"step": step}, ensure_ascii=False),
                        }
                    if "final_answer" in payload:
                        final_answer = payload["final_answer"]
                        yield {
                            "event": "final",
                            "data": json.dumps({"answer": final_answer}, ensure_ascii=False),
                        }
        except Exception as exc:  # noqa: BLE001
            logger.error(f"图执行异常：{exc}")
            final_answer = f"处理失败：{exc}"
            yield {"event": "final", "data": json.dumps({"answer": final_answer}, ensure_ascii=False)}

        if final_answer:
            store.add(session_id, "assistant", final_answer)
        yield {"event": "done", "data": json.dumps({"session_id": session_id})}

    return EventSourceResponse(event_stream())
