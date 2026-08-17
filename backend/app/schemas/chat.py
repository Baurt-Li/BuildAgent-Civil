"""聊天相关请求/响应模型。"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """发起一轮对话的请求体。"""

    message: str = Field(..., description="用户输入内容")
    session_id: str | None = Field(None, description="会话 ID，缺省则服务端新建")


class AgentInfo(BaseModel):
    """子 Agent 元信息（用于前端侧边栏展示）。"""

    key: str
    name: str
    description: str
    capabilities: list[str]


class SessionCreate(BaseModel):
    """创建会话。"""


class MessageItem(BaseModel):
    """一条消息。"""

    role: Literal["user", "assistant", "system"]
    content: str
