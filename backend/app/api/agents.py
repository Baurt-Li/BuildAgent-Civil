"""子 Agent 元信息接口（供前端侧边栏展示）。"""
from __future__ import annotations

from fastapi import APIRouter

from app.agents.registry import PUBLIC_AGENT_INFO

router = APIRouter(prefix="/api", tags=["agents"])


@router.get("/agents")
def list_agents() -> dict:
    return {"agents": PUBLIC_AGENT_INFO}
