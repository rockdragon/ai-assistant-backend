# src/agents/langgraph/session_manager.py
from typing import Dict, Any
from datetime import datetime, timedelta
import asyncio


class SessionManager:
    """session_id に基づくセッション管理"""

    def __init__(self, ttl_minutes: int = 30):
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.ttl = timedelta(minutes=ttl_minutes)
        self._cleanup_task = None

    def get_session(self, session_id: str) -> Dict[str, Any]:
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "context": {},
                "messages": [],
                "recommended_tracks": [],
                "companies_discussed": [],
                "created_at": datetime.now(),
                "last_access": datetime.now()
            }

        session = self.sessions[session_id]
        session["last_access"] = datetime.now()

        session.setdefault("recommended_tracks", [])
        session.setdefault("companies_discussed", [])

        return session

    def update_session(self, session_id: str, updates: Dict[str, Any]):
        session = self.get_session(session_id)

        for key, value in updates.items():
            if isinstance(value, (list, dict)):
                import copy
                session[key] = copy.deepcopy(value)
            else:
                session[key] = value

        session["last_access"] = datetime.now()

    def clear_session(self, session_id: str):
        if session_id in self.sessions:
            del self.sessions[session_id]

    async def cleanup_expired_sessions(self):
        """期限切れセッションのクリーンアップ"""
        while True:
            await asyncio.sleep(300)  # 5分ごとにチェックする
            now = datetime.now()
            expired = [
                sid for sid, session in self.sessions.items()
                if now - session["last_access"] > self.ttl
            ]
            for sid in expired:
                del self.sessions[sid]
                print(f"Cleaned up expired session: {sid}")

    def start_cleanup(self):
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self.cleanup_expired_sessions())


# Singletonパターン
_session_manager = None


def get_session_manager() -> SessionManager:
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager(ttl_minutes=30)
        _session_manager.start_cleanup()
    return _session_manager