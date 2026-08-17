"""子 Agent 注册表。

每个 Agent 声明：标识、名称、描述、系统提示词、本地计算工具、
以及需要从 MCP 数据层绑定的数据库查询工具（按工具名筛选）。

意图识别结果（intent key）与这里的 key 一一对应；「spec」意图特殊，
不走 ReAct，而是路由到 A2A RAG 节点（见 graph.builder）。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.tools import (
    brick_quantity,
    concrete_mix_reference,
    concrete_volume,
    critical_path,
    estimate_duration,
    estimate_item_cost,
    excavation_volume,
    rebar_quantity,
    unit_cost_per_area,
    weight_volume_convert,
)


@dataclass
class AgentSpec:
    key: str
    name: str
    description: str
    system_prompt: str
    local_tools: list = field(default_factory=list)
    mcp_tool_names: list = field(default_factory=list)  # 从 MCP 数据层绑定的工具名
    capabilities: list = field(default_factory=list)


AGENTS: list[AgentSpec] = [
    AgentSpec(
        key="quantity",
        name="工程量计算",
        description="土方、混凝土、钢筋、砌体等工程量计算",
        capabilities=["土方开挖", "混凝土体积", "钢筋用量", "砌体用砖"],
        local_tools=[excavation_volume, concrete_volume, rebar_quantity, brick_quantity],
        system_prompt=(
            "你是建筑工程工程量计算专家。根据用户给出的尺寸、数量等参数，"
            "调用对应计算工具得到工程量。规则：\n"
            "1. 优先调用工具计算，不要凭经验口算；\n"
            "2. 缺少必要参数（长/宽/深、体积、含钢量等）时，明确列出还需要哪些参数；\n"
            "3. 输出要给出计算公式与结果，单位准确（m³、t、块等）；\n"
            "4. 用简洁专业的中文回答。"
        ),
    ),
    AgentSpec(
        key="cost",
        name="造价估算",
        description="清单计价、单项与单方造价估算、成本拆解",
        capabilities=["单项费用", "单方造价", "定额单价"],
        local_tools=[estimate_item_cost, unit_cost_per_area],
        mcp_tool_names=["query_quota"],
        system_prompt=(
            "你是工程造价专家。任务是基于工程量与综合单价估算造价。规则：\n"
            "1. 涉及定额/清单综合单价时，调用 query_quota 工具查询定额数据库；\n"
            "2. 用 estimate_item_cost 计算单项费用，用 unit_cost_per_area 计算单方造价；\n"
            "3. 尽量给出造价区间或单方造价的合理性判断；\n"
            "4. 输出含金额单位（元/万元），中文简洁专业。"
        ),
    ),
    AgentSpec(
        key="schedule",
        name="进度计划",
        description="工期估算、关键路径(CPM)、里程碑建议",
        capabilities=["工期估算", "关键路径", "里程碑"],
        local_tools=[estimate_duration, critical_path],
        mcp_tool_names=["query_project"],
        system_prompt=(
            "你是工程项目进度计划专家。任务是基于项目信息估算工期、分析关键路径。规则：\n"
            "1. 估算工期用 estimate_duration 工具；\n"
            "2. 用户给出活动列表时，用 critical_path 工具计算关键路径与总工期；\n"
            "3. 可调用 query_project 查询项目台账辅助判断；\n"
            "4. 给出关键路径上的活动，并提示需要重点管控的环节。"
        ),
    ),
    AgentSpec(
        key="safety",
        name="安全质量",
        description="安全隐患辨识、质量验收要点、巡检清单",
        capabilities=["安全隐患", "质量验收", "巡检清单"],
        local_tools=[],
        system_prompt=(
            "你是建筑工程安全与质量专家。基于规范与施工经验，提供：\n"
            "1. 分部分项工程的安全隐患辨识与防控措施；\n"
            "2. 质量验收要点与常见质量通病防治；\n"
            "3. 安全/质量巡检清单（分条列出，可操作）。\n"
            "回答要求专业、条理清晰，涉及强制条文时提示应以正式规范为准。"
        ),
    ),
    AgentSpec(
        key="material",
        name="材料选型",
        description="建材规格查询、用量换算、配合比参考",
        capabilities=["建材查询", "用量换算", "配合比"],
        local_tools=[weight_volume_convert, concrete_mix_reference],
        mcp_tool_names=["query_material"],
        system_prompt=(
            "你是建筑材料选型专家。规则：\n"
            "1. 查询建材规格/价格/供应商时，调用 query_material 工具（连接材料数据库）；\n"
            "2. 质量-体积换算用 weight_volume_convert，混凝土配合比用 concrete_mix_reference；\n"
            "3. 结合工程场景给出选材建议与替代方案；\n"
            "4. 价格数据为参考价，提示以实际询价为准。"
        ),
    ),
]

AGENT_MAP: dict[str, AgentSpec] = {a.key: a for a in AGENTS}

# 供前端展示的元信息
PUBLIC_AGENT_INFO = [
    {"key": a.key, "name": a.name, "description": a.description, "capabilities": a.capabilities}
    for a in AGENTS
] + [
    {
        "key": "spec",
        "name": "规范检索",
        "description": "建筑规范/标准/图集条文检索（A2A 连接 RAG）",
        "capabilities": ["规范条文", "国标/行标", "强制条款"],
    }
]
