"""进度计划工具（工期估算 + 关键路径 CPM）。"""
from __future__ import annotations

import json

from langchain_core.tools import tool


@tool
def estimate_duration(area: float, project_type: str) -> str:
    """按建筑面积与项目类型估算定额工期。

    参数：
        area: 建筑面积 (m²)
        project_type: 项目类型（住宅 / 公建 / 市政 / 厂房）
    经验系数（天/m²，粗略参考，仅供估算）：
        住宅 0.006，公建 0.009，市政 0.004，厂房 0.005
    """
    rate = {"住宅": 0.006, "公建": 0.009, "市政": 0.004, "厂房": 0.005}
    r = rate.get(project_type)
    if r is None:
        return f"暂不支持项目类型「{project_type}」，可选：住宅 / 公建 / 市政 / 厂房"
    days = area * r
    return f"{project_type}项目估算工期：约 {days:.0f} 天 ≈ {days / 30:.1f} 个月（{area:g} m² × {r} 天/m²）"


@tool
def critical_path(activities_json: str) -> str:
    """计算项目关键路径与总工期（CPM 关键路径法）。

    参数：
        activities_json: JSON 数组字符串，每个活动包含 name(名称)、duration(工期/天)、
                         deps(前置活动名称列表)。
        示例：[{"name":"A","duration":5,"deps":[]},{"name":"B","duration":3,"deps":["A"]}]
    返回：总工期、关键路径、各活动的最早/最晚时间。
    """
    try:
        acts = json.loads(activities_json)
    except json.JSONDecodeError:
        return "输入 JSON 解析失败，请确认活动列表格式正确。"

    names = {a["name"] for a in acts}
    for a in acts:
        for d in a.get("deps", []):
            if d not in names:
                return f"活动「{a['name']}」引用了不存在的前置活动「{d}」"

    # 拓扑排序（Kahn）
    indeg = {a["name"]: len(a.get("deps", [])) for a in acts}
    children: dict[str, list[str]] = {a["name"]: [] for a in acts}
    for a in acts:
        for d in a.get("deps", []):
            children[d].append(a["name"])

    order: list[str] = []
    queue = [n for n, d in indeg.items() if d == 0]
    while queue:
        n = queue.pop(0)
        order.append(n)
        for c in children[n]:
            indeg[c] -= 1
            if indeg[c] == 0:
                queue.append(c)
    if len(order) != len(acts):
        return "活动之间存在循环依赖，无法计算关键路径。"

    dur = {a["name"]: a["duration"] for a in acts}
    # 前向：ES / EF
    es = {n: 0 for n in order}
    for n in order:
        for c in children[n]:
            es[c] = max(es[c], es[n] + dur[n])
    total = max(es[n] + dur[n] for n in order)

    # 后向：LF / LS（按拓扑逆序，先算后继的 LS）
    lf: dict[str, int] = {n: total for n in order}
    ls: dict[str, int] = {}
    for n in reversed(order):
        for s in children[n]:
            lf[n] = min(lf[n], ls[s])
        ls[n] = lf[n] - dur[n]

    critical = [n for n in order if es[n] == ls[n]]
    lines = [
        f"总工期：{total} 天",
        f"关键路径：{' → '.join(critical)}",
        "各活动时间（ES/EF/LS/LF）：",
    ]
    for n in order:
        mark = " ★" if n in critical else ""
        lines.append(f"  {n}: ES={es[n]}, EF={es[n]+dur[n]}, LS={ls[n]}, LF={lf[n]}, 工期={dur[n]}{mark}")
    return "\n".join(lines)
