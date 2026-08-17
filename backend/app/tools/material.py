"""材料选型与用量换算工具。"""
from __future__ import annotations

from langchain_core.tools import tool


@tool
def weight_volume_convert(value: float, density: float, direction: str) -> str:
    """质量与体积换算：m = ρ·V。

    参数：
        value: 已知量（质量 kg 或 体积 m³）
        density: 材料密度 (kg/m³)
        direction: 换算方向，"mass_to_volume"（已知质量求体积）或
                   "volume_to_mass"（已知体积求质量）
    """
    if direction == "volume_to_mass":
        mass = value * density
        return f"体积 {value:g} m³ → 质量 {mass:.1f} kg ≈ {mass / 1000:.3f} t（密度 {density} kg/m³）"
    if direction == "mass_to_volume":
        vol = value / density
        return f"质量 {value:g} kg → 体积 {vol:.4f} m³（密度 {density} kg/m³）"
    return "direction 参数错误，可选 volume_to_mass 或 mass_to_volume"


@tool
def concrete_mix_reference(strength_grade: str) -> str:
    """查询常用混凝土配合比参考（每 m³ 材料用量，仅供参考，需试验确定）。

    参数：
        strength_grade: 强度等级（C20 / C25 / C30 / C40）
    返回：每 m³ 水泥、砂、石、水用量（kg）。
    """
    mixes = {
        "C20": {"水泥": 310, "砂": 720, "石子": 1200, "水": 185},
        "C25": {"水泥": 360, "砂": 680, "石子": 1200, "水": 180},
        "C30": {"水泥": 410, "砂": 640, "石子": 1180, "水": 175},
        "C40": {"水泥": 480, "砂": 600, "石子": 1150, "水": 170},
    }
    mix = mixes.get(strength_grade.upper())
    if mix is None:
        return f"暂不支持强度等级「{strength_grade}」，可选：C20 / C25 / C30 / C40"
    detail = "，".join(f"{k} {v}kg" for k, v in mix.items())
    return f"{strength_grade} 混凝土每 m³ 参考用量：{detail}（仅供参考，需现场试验确定）"
