"""应用配置。

统一从项目根目录的 .env 文件与环境变量读取，避免在代码中硬编码密钥。
所有服务（FastAPI / MCP Server / A2A RAG Stub）共享同一套配置语义。
"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录：buildagent/backend/app/core/config.py -> 向上三级即项目根
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """全局配置（环境变量名大小写不敏感，LLM_API_KEY -> llm_api_key）。"""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---- 大模型（DeepSeek，OpenAI 兼容）----
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_api_key: str = ""
    llm_model_name: str = "deepseek-chat"
    llm_temperature: float = 0.1

    # ---- MySQL ----
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = "123456"
    db_name: str = "buildagent"

    # ---- MCP 数据层 ----
    mcp_construction_url: str = "http://127.0.0.1:8100/mcp"

    # ---- A2A RAG（同事负责的规范检索节点）----
    a2a_rag_url: str = "http://127.0.0.1:9000"

    # ---- 服务端口 ----
    backend_port: int = 8000
    mcp_server_port: int = 8100
    a2a_rag_stub_port: int = 9000


# 全局单例，供各模块 import
settings = Settings()
