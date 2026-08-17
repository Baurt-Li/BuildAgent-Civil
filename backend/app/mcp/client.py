"""MCP 数据层客户端封装。

通过 langchain-mcp-adapters 连接远程 MCP Server（construction_mcp），
把数据库查询工具（query_material / query_quota / query_project）转成
LangChain 工具，供 LangGraph 子 Agent 在 ReAct 循环中调用。

设计要点：
1. 优雅降级：MCP Server 连不上时系统仍可运行（本地计算工具不依赖数据库）。
2. 连接自愈：streamable-http 会话长时间闲置会被服务端终止，导致后续工具调用挂起。
   因此这里给每个 MCP 工具包一层 wrapper —— 内部 8s 超时，超时/异常时重建连接并重试一次。
"""
from __future__ import annotations

import asyncio

from langchain_mcp_adapters.client import MultiServerMCPClient

from app.core.config import settings
from app.core.logging import logger

_WRAP_TIMEOUT = 8   # 单次 MCP 工具调用内部超时（秒）


class MCPClient:
    """管理远程 MCP Server 连接与工具缓存。"""

    def __init__(self) -> None:
        self._client = MultiServerMCPClient(
            {
                "construction": {
                    "url": settings.mcp_construction_url,
                    "transport": "streamable_http",
                }
            }
        )
        self._tools: list = []
        self._available = False
        self._tools_lock = asyncio.Lock()

    async def start(self) -> None:
        """建立连接并加载工具（在 FastAPI lifespan 中调用一次）。"""
        await self._load_tools()

    async def _load_tools(self) -> None:
        """（重新）加载工具列表。"""
        try:
            tools = await asyncio.wait_for(self._client.get_tools(), timeout=20)
            self._tools = tools
            self._available = True
            logger.info(f"MCP 工具加载成功：{[t.name for t in tools]}")
        except Exception as exc:  # noqa: BLE001
            self._available = False
            logger.warning(
                f"MCP Server 连接失败（{settings.mcp_construction_url}）：{exc}。"
                "材料/定额查询类工具将不可用，其余功能不受影响。"
            )

    async def reload(self) -> None:
        """重建连接并重新加载工具（会话失效时调用）。"""
        async with self._tools_lock:
            logger.info("MCP 连接失效，正在重建...")
            try:
                await self._client.aclose()
            except Exception:  # noqa: BLE001
                pass
            self._client = MultiServerMCPClient(
                {
                    "construction": {
                        "url": settings.mcp_construction_url,
                        "transport": "streamable_http",
                    }
                }
            )
            await self._load_tools()

    async def close(self) -> None:
        """关闭连接。"""
        try:
            await self._client.aclose()
        except Exception:  # noqa: BLE001
            pass

    @property
    def available(self) -> bool:
        return self._available

    def _wrap_tool(self, tool) -> object:
        """给 MCP 工具包一层带超时与自愈重试的 wrapper。"""

        async def wrapped(**kwargs) -> str:
            try:
                result = await asyncio.wait_for(tool.ainvoke(kwargs), timeout=_WRAP_TIMEOUT)
                return result
            except asyncio.TimeoutError:
                logger.warning(f"MCP 工具 {tool.name} 调用超时，尝试重建连接重试一次...")
                await self.reload()
                fresh = self._tool_by_name(tool.name)
                if fresh is None:
                    raise
                result = await asyncio.wait_for(fresh.ainvoke(kwargs), timeout=_WRAP_TIMEOUT)
                return result
            except Exception as exc:  # noqa: BLE001 —— 连接类异常也触发重连重试
                logger.warning(f"MCP 工具 {tool.name} 调用异常（{exc}），尝试重建连接重试一次...")
                await self.reload()
                fresh = self._tool_by_name(tool.name)
                if fresh is None:
                    raise
                return await fresh.ainvoke(kwargs)

        wrapped.name = tool.name  # ReAct 循环按 name 路由
        return wrapped

    def _tool_by_name(self, name: str):
        for t in self._tools:
            if t.name == name:
                return t
        return None

    def tools_by_names(self, names: list[str]) -> list:
        """按工具名筛选工具（返回带自愈的 wrapper）。"""
        wanted = set(names)
        return [self._wrap_tool(t) for t in self._tools if t.name in wanted]


# 全局单例
mcp_client = MCPClient()
