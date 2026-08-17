"""BuildAgent 建工智脑 — FastAPI 入口。

启动：cd backend && uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_openai import ChatOpenAI

from app.api import agents, chat
from app.core.config import settings
from app.core.logging import logger
from app.core.session import session_store
from app.graph.builder import build_graph
from app.mcp.client import mcp_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：初始化 LLM、MCP 连接、LangGraph。"""
    if not settings.llm_api_key:
        logger.warning("LLM_API_KEY 未配置，请在 .env 中填写。")

    llm = ChatOpenAI(
        model=settings.llm_model_name,
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        temperature=settings.llm_temperature,
    )

    # 连接 MCP 数据层（失败会自动降级，不影响启动）
    await mcp_client.start()

    graph = build_graph(llm)

    app.state.llm = llm
    app.state.graph = graph
    app.state.session_store = session_store

    logger.info("BuildAgent 后端就绪。")
    yield

    await mcp_client.close()
    logger.info("BuildAgent 后端已关闭。")


app = FastAPI(
    title="BuildAgent 建工智脑",
    description="建筑工程领域多智能体系统（LangGraph 编排 + A2A 连接 RAG）",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境请收紧为前端域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(agents.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "mcp_available": mcp_client.available}
