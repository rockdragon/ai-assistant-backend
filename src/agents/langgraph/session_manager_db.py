from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import asyncio
import copy
from sqlalchemy import Column, String, DateTime, Text, Index
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import sessionmaker
from src.database.db import engine, Base


class LanggraphSession(Base):
    """LangGraph 会話データのモデル"""

    __tablename__ = "langgraph_sessions"

    session_id = Column(String(255), primary_key=True)
    user_id = Column(String(255), nullable=False, index=True)
    context = Column(JSON)  # 上下文信息
    messages = Column(JSON)  # 消息历史
    recommended_tracks = Column(JSON)  # 推荐音乐列表
    companies_discussed = Column(JSON)  # 讨论过的公司列表
    created_at = Column(DateTime, default=datetime.now)
    last_access = Column(DateTime, default=datetime.now)
    expires_at = Column(DateTime, index=True)

    __table_args__ = (Index("idx_expires_at", "expires_at"),)


class SessionManagerDB:
    """基于 SQLite 数据库的会话管理器"""

    def __init__(self, ttl_minutes: int = 30):
        self.ttl = timedelta(minutes=ttl_minutes)
        self._cleanup_task = None
        self.SessionLocal = sessionmaker(engine, expire_on_commit=False)
        # 确保表存在
        Base.metadata.create_all(engine)

    def _get_db_session(self):
        """获取数据库会话"""
        return self.SessionLocal()

    def _serialize_session_data(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """序列化会话数据，确保所有数据都可以 JSON 序列化"""
        serialized = {}
        for key, value in session_data.items():
            if isinstance(value, datetime):
                serialized[key] = value.isoformat()
            elif isinstance(value, (list, dict)):
                serialized[key] = copy.deepcopy(value)
            else:
                serialized[key] = value
        return serialized

    def _deserialize_session_data(self, db_session: LanggraphSession) -> Dict[str, Any]:
        """反序列化会话数据"""
        session_data = {
            "context": db_session.context or {},
            "messages": db_session.messages or [],
            "recommended_tracks": db_session.recommended_tracks or [],
            "companies_discussed": db_session.companies_discussed or [],
            "created_at": db_session.created_at,
            "last_access": db_session.last_access,
        }
        return session_data

    def get_session(self, session_id: str, user_id: str = "default") -> Dict[str, Any]:
        """获取会话状态"""
        db = self._get_db_session()
        try:
            # 查找现有会话
            db_session = (
                db.query(LanggraphSession)
                .filter(LanggraphSession.session_id == session_id)
                .first()
            )

            now = datetime.now()

            if db_session:
                # 检查是否过期
                if db_session.expires_at and now > db_session.expires_at:
                    db.delete(db_session)
                    db.commit()
                    db_session = None
                else:
                    # 更新最后访问时间和过期时间
                    db_session.last_access = now
                    db_session.expires_at = now + self.ttl
                    db.commit()
                    return self._deserialize_session_data(db_session)

            # 创建新会话
            if not db_session:
                new_session = LanggraphSession(
                    session_id=session_id,
                    user_id=user_id,
                    context={},
                    messages=[],
                    recommended_tracks=[],
                    companies_discussed=[],
                    created_at=now,
                    last_access=now,
                    expires_at=now + self.ttl,
                )
                db.add(new_session)
                db.commit()
                db.refresh(new_session)
                return self._deserialize_session_data(new_session)

        finally:
            db.close()

    def update_session(
        self, session_id: str, updates: Dict[str, Any], user_id: str = "default"
    ):
        """更新会话状态（深拷贝，避免引用问题）"""
        db = self._get_db_session()
        try:
            db_session = (
                db.query(LanggraphSession)
                .filter(LanggraphSession.session_id == session_id)
                .first()
            )

            if not db_session:
                # 如果会话不存在，创建新会话
                now = datetime.now()
                db_session = LanggraphSession(
                    session_id=session_id,
                    user_id=user_id,
                    context={},
                    messages=[],
                    recommended_tracks=[],
                    companies_discussed=[],
                    created_at=now,
                    last_access=now,
                    expires_at=now + self.ttl,
                )
                db.add(db_session)

            # 更新字段
            now = datetime.now()
            for key, value in updates.items():
                if isinstance(value, (list, dict)):
                    # 对于列表和字典，进行深拷贝
                    db_session_value = copy.deepcopy(value)
                else:
                    db_session_value = value

                if key == "context":
                    db_session.context = db_session_value
                elif key == "messages":
                    db_session.messages = db_session_value
                elif key == "recommended_tracks":
                    db_session.recommended_tracks = db_session_value
                elif key == "companies_discussed":
                    db_session.companies_discussed = db_session_value
                else:
                    # 对于其他字段，存储在 context 中
                    if db_session.context is None:
                        db_session.context = {}
                    db_session.context[key] = db_session_value

            db_session.last_access = now
            db_session.expires_at = now + self.ttl
            db.commit()

        finally:
            db.close()

    def clear_session(self, session_id: str):
        """清除会话"""
        db = self._get_db_session()
        try:
            db_session = (
                db.query(LanggraphSession)
                .filter(LanggraphSession.session_id == session_id)
                .first()
            )
            if db_session:
                db.delete(db_session)
                db.commit()
        finally:
            db.close()

    def get_all_sessions(
        self, user_id: Optional[str] = None
    ) -> Dict[str, Dict[str, Any]]:
        """获取所有会话（用于调试和管理）"""
        db = self._get_db_session()
        try:
            query = db.query(LanggraphSession)
            if user_id:
                query = query.filter(LanggraphSession.user_id == user_id)

            db_sessions = query.all()
            result = {}
            for db_session in db_sessions:
                result[db_session.session_id] = self._deserialize_session_data(
                    db_session
                )
            return result
        finally:
            db.close()

    async def cleanup_expired_sessions(self):
        """清理过期会话"""
        while True:
            await asyncio.sleep(300)  # 每5分钟检查一次
            db = self._get_db_session()
            try:
                now = datetime.now()
                expired_count = (
                    db.query(LanggraphSession)
                    .filter(LanggraphSession.expires_at < now)
                    .delete()
                )
                db.commit()
                if expired_count > 0:
                    print(f"Cleaned up {expired_count} expired sessions")
            except Exception as e:
                print(f"Error cleaning up expired sessions: {e}")
            finally:
                db.close()

    def start_cleanup(self):
        """启动清理任务"""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self.cleanup_expired_sessions())

    def stop_cleanup(self):
        """停止清理任务"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            self._cleanup_task = None

    def get_session_count(self, user_id: Optional[str] = None) -> int:
        """获取会话数量"""
        db = self._get_db_session()
        try:
            query = db.query(LanggraphSession)
            if user_id:
                query = query.filter(LanggraphSession.user_id == user_id)
            return query.count()
        finally:
            db.close()


# 全局单例
_session_manager_db = None


def get_session_manager_db() -> SessionManagerDB:
    """获取数据库会话管理器单例"""
    global _session_manager_db
    if _session_manager_db is None:
        _session_manager_db = SessionManagerDB(ttl_minutes=30)
        _session_manager_db.start_cleanup()
    return _session_manager_db
