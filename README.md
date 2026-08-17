# BuildAgent · 建工智脑

建筑工程领域多智能体系统。以 **LangGraph** 做编排，**A2A** 仅用于连接同事负责的
**RAG 规范检索节点**（解耦），前端 **Vue3（Apple 极简风）** + 后端 **FastAPI**。

> 参考架构：`SmartVoyage`（旅行多智能体）。本项目的核心升级是把原来「意图识别 + `if/elif`
> 串行遍历 + `asyncio.run` 调 A2A」的过程式编排，重构为 LangGraph 状态图，支持**多意图并行
> fan-out**、**节点级流式**，并把 A2A 收窄到「只连 RAG」一处，实现与检索团队的彻底解耦。

---

## 一、架构

```
┌──────────────────────────────────────────────┐
│  Vue3 前端（Apple 极简风）                    │
│  Vite + TS + Pinia + SSE 流式渲染             │
└───────────────┬──────────────────────────────┘
                │ REST + SSE（POST /api/chat 流式）
┌───────────────▼──────────────────────────────┐
│  FastAPI 后端（API 网关 + 会话管理 + lifespan）│
└───────────────┬──────────────────────────────┘
                │ graph.astream(..., stream_mode="updates")
┌───────────────▼──────────────────────────────┐
│  LangGraph 编排层（单图）                     │
│  意图识别 → 条件路由（多意图并行 Send）        │
│  → 子Agent节点(ReAct+工具) → 汇总合成          │
└──────┬──────────────────────────┬────────────┘
       │ 工具调用（langchain-mcp-adapters）      │ A2A 客户端
┌──────▼──────────────┐   ┌───────▼────────────┐
│  MCP 数据层          │   │  A2A RAG Agent      │
│  FastMCP + MySQL     │   │  同事负责（规范检索） │
│  (建材/定额/项目)     │   │  附 mock stub 可联调  │
└─────────────────────┘   └────────────────────┘
```

**关键解耦点：**

- **LangGraph ↔ MCP**：子 Agent 经 `langchain-mcp-adapters` 远程调用 MCP Server，
  数据库只在 MCP 层可见；MCP 挂了会自动降级，本地计算工具（工程量/进度）不受影响。
- **LangGraph ↔ RAG**：规范检索走 **A2A**（官方 `a2a-sdk`），主系统只依赖 A2A 客户端协议，
  不感知 RAG 内部实现（向量库 / 检索策略）。同事交付前可用内置 `rag_server_stub` 独立联调。

---

## 二、子 Agent

| key | 名称 | 能力 | 数据来源 |
|---|---|---|---|
| `quantity` | 工程量计算 | 土方、混凝土、钢筋、砌体 | 本地计算工具 |
| `cost` | 造价估算 | 清单计价、单项/单方造价 | 本地工具 + MCP 定额 |
| `schedule` | 进度计划 | 工期估算、关键路径(CPM) | 本地工具 + MCP 项目台账 |
| `safety` | 安全质量 | 隐患辨识、验收要点、巡检清单 | LLM 领域知识 |
| `material` | 材料选型 | 建材查询、用量换算、配合比 | 本地工具 + MCP 建材库 |
| `spec` | 规范检索 | 规范/标准/图集条文 | **A2A → RAG** |

---

## 三、目录结构

```
buildagent/
├── environment.yml                 # conda 环境定义
├── .env.example                    # 环境变量模板（复制为 .env）
├── sql/init_schema.sql             # MySQL 建库建表 + 种子数据
├── mcp_server/construction_mcp.py  # MCP 数据层（独立进程，端口 8100）
├── backend/app/
│   ├── main.py                     # FastAPI 入口 + lifespan
│   ├── core/                       # config / logging / session
│   ├── schemas/                    # Pydantic 模型
│   ├── api/                        # chat(SSE) / agents
│   ├── graph/                      # LangGraph 编排
│   │   ├── state.py  builder.py  prompts.py
│   │   └── nodes/                  # intent / agent_nodes / rag / synthesize
│   ├── agents/registry.py          # 子 Agent 定义（角色+工具）
│   ├── tools/                      # 本地计算工具（纯函数）
│   ├── mcp/client.py               # MCP 客户端封装
│   └── a2a/                        # rag_client.py + rag_server_stub.py
└── frontend/                       # Vue3 前端（Vite + TS + Pinia）
    └── src/ (App.vue / api / stores / components / styles)
```

---

## 四、快速开始

### 1. 创建 conda 环境

```bash
conda env create -f environment.yml
conda activate buildagent
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，至少填写 LLM_API_KEY 与数据库口令
```

### 3. 初始化 MySQL

```bash
mysql -uroot -p < sql/init_schema.sql
```

### 4. 启动后端服务（按依赖顺序，各开一个终端）

```bash
# ① MCP 数据层（项目根目录）
python mcp_server/construction_mcp.py

# ② A2A RAG 桩（backend 目录下，同事交付前用）
cd backend && python -m app.a2a.rag_server_stub

# ③ FastAPI 后端（backend 目录下）
cd backend && uvicorn app.main:app --reload --port 8000
```

### 5. 启动前端

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173
```

浏览器打开 `http://localhost:5173`，即可对话。

---

## 五、配置项（.env）

| 变量 | 说明 | 默认 |
|---|---|---|
| `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL_NAME` | DeepSeek（OpenAI 兼容） | `deepseek-chat` |
| `DB_*` | MySQL 连接 | `localhost:3306/buildagent` |
| `MCP_CONSTRUCTION_URL` | MCP 数据层地址 | `http://127.0.0.1:8100/mcp` |
| `A2A_RAG_URL` | RAG 检索服务地址（同事提供） | `http://127.0.0.1:9000` |

---

## 六、A2A 解耦说明（对接 RAG 团队）

- 主系统通过 `backend/app/a2a/rag_client.py` 的 `query_rag(query)` 调用 RAG，
  协议为标准 A2A（AgentCard + Message）。
- RAG 团队只需实现一个遵循 A2A 协议的 Agent，暴露 AgentCard，返回文本 artifact；
  `rag_server_stub.py` 是一个可直接运行的参考实现（内置示例条文）。
- **切换**：把 `.env` 的 `A2A_RAG_URL` 指向真实 RAG 服务地址即可，主系统零改动。
- 注：不同 `a2a-sdk` 版本字段拼写可能有差异（`Artefact`/`Artifact`），联调时以所装版本为准。

---

## 七、扩展点

1. **多轮上下文**：`core/session.py` 已存会话历史，可将历史注入 `intent` 节点的 prompt。
2. **Token 级流式**：当前为节点级流式；可将 `run_reasoning_agent` 改为
   `astream_events` 以逐 token 推送。
3. **会话存储**：`SessionStore` 为内存实现，可替换为 Redis/数据库。
4. **新增子 Agent**：在 `agents/registry.py` 注册 + `tools/` 加工具，`builder.py` 自动接入。
