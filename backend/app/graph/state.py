"""LangGraph 状态定义。"""
from __future__ import annotations

from typing import Annotated, TypedDict


def _merge_dict(left: dict, right: dict) -> dict:
    """sub_answers 的 reducer：多子 Agent 并行写结果时合并。"""
    merged = dict(left)
    merged.update(right)
    return merged


def _last_value(left: str, right: str) -> str:
    """current_step 的 reducer：并行写进度时取最新到达的值。"""
    return right


class GraphState(TypedDict, total=False):
    """主图状态（total=False 允许节点只返回部分字段）。"""

    query: str                                  # 用户原始输入
    intents: list[str]                          # 意图识别结果
    follow_up: str                              # 追问消息（意图不明确时非空）
    sub_answers: Annotated[dict, _merge_dict]   # 各子 Agent 答案 {intent: answer}
    current_step: Annotated[str, _last_value]   # 当前执行阶段（并行写时取最新）
    final_answer: str                           # 最终汇总答案
