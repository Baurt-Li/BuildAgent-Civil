"""建筑工程 MCP 数据层。

独立进程，通过 streamable-http 暴露建材 / 定额 / 项目查询工具。
主系统（LangGraph 子 Agent）经 langchain-mcp-adapters 远程调用本服务，
从而与 MySQL 解耦 —— 数据库只在本层可见。

启动：python mcp_server/construction_mcp.py  （端口 8100）
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# 加载项目根目录 .env
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

# ---- 数据库配置 ----
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "123456")
DB_NAME = os.getenv("DB_NAME", "buildagent")

MCP_PORT = int(os.getenv("MCP_SERVER_PORT", "8100"))


def _get_conn() -> pymysql.connections.Connection:
    """每次调用新建连接（工具调用频率低，简单可靠）。"""
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def _query(sql: str, params: tuple) -> str:
    """执行参数化查询并返回 JSON 字符串（防 SQL 注入）。"""
    conn = _get_conn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
    finally:
        conn.close()

    if rows:
        return json.dumps({"status": "success", "data": rows}, ensure_ascii=False, default=str)
    return json.dumps({"status": "no_data", "message": "未找到匹配数据，请调整查询条件。"},
                      ensure_ascii=False)


# 创建 MCP 服务器
mcp = FastMCP(
    name="ConstructionTools",
    instructions="建筑工程数据查询工具：建材目录、定额/清单、项目台账。仅支持查询，禁止写操作。",
    host="127.0.0.1",
    port=MCP_PORT,
)


@mcp.tool()
def query_material(keyword: str, category: str = "") -> str:
    """按名称关键词或类别查询建材目录。

    参数：
        keyword: 材料名称关键词，如 '螺纹钢'、'水泥'；传空串则按类别返回全部
        category: 可选类别，如 水泥/钢材/混凝土/砌体/防水/砂石
    返回：材料名称、规格、单位、密度、参考单价、供应商。
    """
    sql = "SELECT name, category, spec, unit, density, ref_price, supplier FROM material_catalog WHERE 1=1"
    params: list = []
    if keyword:
        sql += " AND name LIKE %s"
        params.append(f"%{keyword}%")
    if category:
        sql += " AND category = %s"
        params.append(category)
    sql += " LIMIT 20"
    return _query(sql, tuple(params))


@mcp.tool()
def query_quota(keyword: str) -> str:
    """按编码或项目名称关键词查询定额/清单项。

    参数：
        keyword: 定额编码（如 '010402001001'）或项目名称关键词（如 '矩形柱'、'防水'）
    返回：编码、项目名称、单位、人工/材料/机械费、综合单价。
    """
    sql = (
        "SELECT quota_code, item_name, unit, labor_cost, material_cost, machine_cost, composite_price "
        "FROM quota_items WHERE quota_code = %s OR item_name LIKE %s LIMIT 20"
    )
    return _query(sql, (keyword, f"%{keyword}%"))


@mcp.tool()
def query_project(keyword: str = "") -> str:
    """查询项目台账。

    参数：
        keyword: 项目名称关键词，传空串返回全部
    返回：项目名称、类型、建筑面积、概算造价、开工日期、计划工期。
    """
    sql = "SELECT project_name, project_type, area_m2, budget, start_date, duration_days FROM project_archive WHERE 1=1"
    params: list = []
    if keyword:
        sql += " AND project_name LIKE %s"
        params.append(f"%{keyword}%")
    sql += " LIMIT 20"
    return _query(sql, tuple(params))


if __name__ == "__main__":
    print(f"[MCP] ConstructionTools 启动，端口 {MCP_PORT}，数据库 {DB_HOST}:{DB_PORT}/{DB_NAME}")
    mcp.run(transport="streamable-http")
