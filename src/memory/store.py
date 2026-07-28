from typing import Dict, List


class SessionMemory:
    def __init__(self):
        self._store: Dict[str, List[dict]] = {}

    def get_history(self, session_id: str) -> List[dict]:
        return list(self._store.get(session_id, []))

    def append(self, session_id: str, role: str, content: str) -> None:
        self._store.setdefault(session_id, []).append({"role": role, "content": content})

    def trim(self, session_id: str, max_messages: int = 20) -> None:
        """超窗口时做摘要压缩预留：保留首条 + 最近 N-1 条。"""
        hist = self._store.get(session_id)
        if hist and len(hist) > max_messages:
            self._store[session_id] = [hist[0]] + hist[-(max_messages - 1):]
