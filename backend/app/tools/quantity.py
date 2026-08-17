"""工程量计算工具。"""
from __future__ import annotations

from langchain_core.tools import tool


@tool
def excavation_volume(
    length: float, width: float, depth: float, slope_factor: float = 0.0
) -> str:
    """计算基坑/沟槽土方开挖量。

    参数：
        length: 底部长边 (m)
        width:  底部短边 (m)
        depth:  开挖深度 (m)
        slope_factor: 放坡系数（无放坡为 0，如 1:0.5 则取 0.5）
    公式：V = (长×宽 + 长×深×k + 宽×深×k + 4/3×k²×深³)，无放坡时 V = 长×宽×深
    """
    base = length * width * depth
    if slope_factor <= 0:
        v = base
    else:
        k = slope_factor
        v = base + (length + width) * depth * depth * k + (4 / 3) * k * k * depth ** 3
    return (
        f"土方开挖量：{v:.2f} m³\n"
        f"（底长 {length}m × 底宽 {width}m × 深 {depth}m，放坡系数 {slope_factor}）"
    )


@tool
def concrete_volume(
    component: str, length: float, width: float, height: float, count: int = 1
) -> str:
    """计算混凝土构件体积（柱/梁/板/墙等规则构件）。

    参数：
        component: 构件类型（柱/梁/板/墙/基础）
        length: 长度 (m)
        width:  宽度 (m)
        height: 高度或厚度 (m)
        count:  构件数量
    """
    v = length * width * height * count
    return f"{component}混凝土体积：{v:.3f} m³（{length}m×{width}m×{height}m×{count}件）"


@tool
def rebar_quantity(concrete_volume: float, steel_ratio: float) -> str:
    """按含钢量估算钢筋用量。

    参数：
        concrete_volume: 混凝土体积 (m³)
        steel_ratio: 含钢量系数 (kg/m³)，常见参考：框架 60-100，剪力墙 80-120，
                     板 40-80，基础 80-120
    """
    weight_kg = concrete_volume * steel_ratio
    return (
        f"钢筋估算用量：{weight_kg:.0f} kg ≈ {weight_kg / 1000:.3f} t\n"
        f"（混凝土 {concrete_volume} m³ × 含钢量 {steel_ratio} kg/m³）"
    )


@tool
def brick_quantity(wall_area: float, brick_type: str) -> str:
    """计算砌体用砖量。

    参数：
        wall_area: 墙体面积 (m²)
        brick_type: 砖类型（标准砖 / 多孔砖 / 加气块）
    参考每 m² 用量（含灰缝损耗，240 厚墙）：
        标准砖 约 128 块，多孔砖 约 80 块，加气块 约 8.3 块
    """
    rate = {
        "标准砖": 128,
        "多孔砖": 80,
        "加气块": 8.3,
    }
    r = rate.get(brick_type)
    if r is None:
        return f"暂不支持砖类型「{brick_type}」，可选：标准砖 / 多孔砖 / 加气块"
    total = wall_area * r
    return f"砌体用砖量（{brick_type}，240 厚墙）：约 {total:.0f} 块（{wall_area} m² × {r} 块/m²）"
