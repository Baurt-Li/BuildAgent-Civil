"""内存会话存储（单进程演示用，可替换为 Redis/数据库）。"""
from __future__ import annotations

import uuid


class SessionStore:
    """简单的会话历史存储。生产环境可替换为 Redis 或数据库实现。"""

    def __init__(self) -> None:
        self._store: dict[str, list[dict]] = {}

    def create(self) -> str:
        session_id = uuid.uuid4().hex
        self._store[session_id] = []
        return session_id

    def add(self, session_id: str, role: str, content: str) -> None:
        if session_id not in self._store:
            self._store[session_id] = []
        self._store[session_id].append({"role": role, "content": content})

    def get(self, session_id: str) -> list[dict]:
        return self._store.get(session_id, [])


session_store = SessionStore()
