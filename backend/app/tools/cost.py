"""造价估算工具。"""
from __future__ import annotations

from langchain_core.tools import tool


@tool
def estimate_item_cost(quantity: float, unit_price: float, item_name: str = "工程项") -> str:
    """计算单项工程费用：工程量 × 综合单价。

    参数：
        quantity: 工程量（与单价的单位一致，如 m³、t、m²）
        unit_price: 综合单价 (元/单位)
        item_name: 项目名称
    """
    total = quantity * unit_price
    return f"{item_name} 费用：{quantity:g} × {unit_price:g} 元 = {total:.2f} 元（{total / 10000:.4f} 万元）"


@tool
def unit_cost_per_area(total_cost: float, area: float) -> str:
    """计算单方造价（每平方米造价）。

    参数：
        total_cost: 总造价 (元)
        area: 建筑面积 (m²)
    """
    unit = total_cost / area
    return f"单方造价：{unit:.2f} 元/m²（总造价 {total_cost:.2f} 元 ÷ 建筑面积 {area:g} m²）"
