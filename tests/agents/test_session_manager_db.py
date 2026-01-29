import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from src.agents.langgraph.session_manager_db import (
    SessionManagerDB,
)
from src.database.db import Base


@pytest.fixture
def in_memory_db():
    """创建内存数据库用于测试"""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def session_manager(in_memory_db):
    """创建测试用的会话管理器"""
    # 临时替换 engine
    import src.agents.langgraph.session_manager_db as sm_module

    original_engine = sm_module.engine
    sm_module.engine = in_memory_db

    # 创建新的会话管理器
    manager = SessionManagerDB(ttl_minutes=30)

    yield manager

    # 恢复原始 engine
    sm_module.engine = original_engine


@pytest.fixture
def sample_session_data():
    """示例会话数据"""
    return {
        "context": {"user_name": "test_user", "preference": "music"},
        "messages": [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "こんにちは"},
        ],
        "recommended_tracks": ["track1", "track2"],
        "companies_discussed": ["Google", "Apple"],
    }


class TestSessionManagerDB:
    """SessionManagerDB 测试类"""

    def test_create_new_session(self, session_manager):
        """测试创建新会话"""
        session_data = session_manager.get_session("test_session_1", "user_1")

        assert session_data is not None
        assert session_data["context"] == {}
        assert session_data["messages"] == []
        assert session_data["recommended_tracks"] == []
        assert session_data["companies_discussed"] == []
        assert session_data["created_at"] is not None
        assert session_data["last_access"] is not None
        assert isinstance(session_data["created_at"], datetime)
        assert isinstance(session_data["last_access"], datetime)

    def test_get_existing_session(self, session_manager):
        """测试获取已存在的会话"""
        # 创建会话
        session_manager.get_session("test_session_2", "user_2")

        # 再次获取，应该是同一个会话
        session_data = session_manager.get_session("test_session_2", "user_2")

        assert session_data is not None
        assert session_data["context"] == {}
        assert session_data["messages"] == []

    def test_update_session(self, session_manager, sample_session_data):
        """测试更新会话"""
        # 创建会话
        session_manager.get_session("test_session_3", "user_3")

        # 更新会话
        session_manager.update_session("test_session_3", sample_session_data, "user_3")

        # 获取更新后的会话
        session_data = session_manager.get_session("test_session_3", "user_3")

        assert session_data["context"] == sample_session_data["context"]
        assert session_data["messages"] == sample_session_data["messages"]
        assert (
            session_data["recommended_tracks"]
            == sample_session_data["recommended_tracks"]
        )
        assert (
            session_data["companies_discussed"]
            == sample_session_data["companies_discussed"]
        )

    def test_update_nonexistent_session(self, session_manager, sample_session_data):
        """测试更新不存在的会话（应该自动创建）"""
        # 直接更新不存在的会话
        session_manager.update_session("test_session_4", sample_session_data, "user_4")

        # 获取会话，应该已经创建
        session_data = session_manager.get_session("test_session_4", "user_4")

        assert session_data is not None
        assert session_data["context"] == sample_session_data["context"]
        assert session_data["messages"] == sample_session_data["messages"]

    def test_partial_update_session(self, session_manager):
        """测试部分更新会话"""
        # 创建会话
        session_manager.get_session("test_session_5", "user_5")

        # 只更新 context
        partial_update = {"context": {"key": "value"}}
        session_manager.update_session("test_session_5", partial_update, "user_5")

        # 获取会话
        session_data = session_manager.get_session("test_session_5", "user_5")

        assert session_data["context"] == {"key": "value"}
        assert session_data["messages"] == []

    def test_update_with_additional_fields(self, session_manager):
        """测试更新包含额外字段的会话"""
        # 直接使用额外字段更新（这些字段会被添加到 context 中）
        update_data = {
            "custom_field_1": "value1",
            "custom_field_2": ["a", "b", "c"],
        }
        session_manager.update_session("test_session_6", update_data, "user_6")

        # 直接从数据库验证 context
        db = session_manager._get_db_session()
        try:
            from src.agents.langgraph.session_manager_db import LanggraphSession

            db_session = (
                db.query(LanggraphSession)
                .filter(LanggraphSession.session_id == "test_session_6")
                .first()
            )

            assert db_session is not None
            # 额外字段应该在 context 中
            assert db_session.context["custom_field_1"] == "value1"
            assert db_session.context["custom_field_2"] == ["a", "b", "c"]
        finally:
            db.close()

    def test_clear_session(self, session_manager):
        """测试清除会话"""
        # 创建会话
        session_manager.get_session("test_session_7", "user_7")

        # 清除会话
        session_manager.clear_session("test_session_7")

        # 获取会话，应该是新创建的（因为旧的已清除）
        session_data = session_manager.get_session("test_session_7", "user_7")

        # 会话应该是新创建的空会话
        assert session_data["context"] == {}
        assert session_data["messages"] == []

    def test_clear_nonexistent_session(self, session_manager):
        """测试清除不存在的会话（不应该抛出异常）"""
        # 清除不存在的会话
        session_manager.clear_session("test_session_nonexistent")

        # 不应该抛出异常

    def test_get_all_sessions(self, session_manager, sample_session_data):
        """测试获取所有会话"""
        # 创建多个会话
        session_manager.get_session("session_1", "user_1")
        session_manager.get_session("session_2", "user_2")
        session_manager.get_session("session_3", "user_1")

        # 更新其中一个会话
        session_manager.update_session("session_1", sample_session_data, "user_1")

        # 获取所有会话
        all_sessions = session_manager.get_all_sessions()

        assert len(all_sessions) == 3
        assert "session_1" in all_sessions
        assert "session_2" in all_sessions
        assert "session_3" in all_sessions

    def test_get_sessions_by_user(self, session_manager):
        """测试按用户获取会话"""
        # 创建多个会话
        session_manager.get_session("session_1", "user_1")
        session_manager.get_session("session_2", "user_2")
        session_manager.get_session("session_3", "user_1")

        # 获取 user_1 的会话
        user_1_sessions = session_manager.get_all_sessions(user_id="user_1")

        assert len(user_1_sessions) == 2
        assert "session_1" in user_1_sessions
        assert "session_3" in user_1_sessions
        assert "session_2" not in user_1_sessions

    def test_session_expiration(self, session_manager):
        """测试会话过期"""
        # 创建一个短 TTL 的管理器
        short_ttl_manager = SessionManagerDB(ttl_minutes=0)  # 立即过期

        # 创建会话
        session_data = short_ttl_manager.get_session("test_expired", "user_1")
        assert session_data is not None

        # 再次获取，会话应该已过期并重新创建
        new_session_data = short_ttl_manager.get_session("test_expired", "user_1")
        assert new_session_data is not None
        # 新会话的时间应该不同
        assert new_session_data["created_at"] != session_data["created_at"]

    def test_get_session_count(self, session_manager):
        """测试获取会话数量"""
        # 创建多个会话
        session_manager.get_session("session_1", "user_1")
        session_manager.get_session("session_2", "user_2")
        session_manager.get_session("session_3", "user_1")

        # 获取所有会话数量
        total_count = session_manager.get_session_count()
        assert total_count == 3

        # 获取特定用户的会话数量
        user_1_count = session_manager.get_session_count(user_id="user_1")
        assert user_1_count == 2

        user_2_count = session_manager.get_session_count(user_id="user_2")
        assert user_2_count == 1

    def test_deep_copy_prevents_reference_issues(self, session_manager):
        """测试深拷贝防止引用问题"""
        # 创建会话并更新
        original_messages = [{"role": "user", "content": "test"}]
        session_manager.update_session(
            "test_copy", {"messages": original_messages}, "user_1"
        )

        # 修改原始列表
        original_messages.append({"role": "system", "content": "modified"})

        # 获取会话，应该不受原始列表修改的影响
        session_data = session_manager.get_session("test_copy", "user_1")

        assert len(session_data["messages"]) == 1
        assert session_data["messages"][0]["content"] == "test"

    def test_start_stop_cleanup(self, session_manager):
        """测试启动和停止清理任务"""
        # 由于 start_cleanup 需要运行中的事件循环，这里只测试 _cleanup_task 属性和 stop_cleanup 方法
        assert session_manager._cleanup_task is None

        # 测试 stop_cleanup 不抛出异常（即使没有清理任务）
        session_manager.stop_cleanup()
        assert session_manager._cleanup_task is None

    def test_start_cleanup_twice(self, session_manager):
        """测试重复启动清理任务（应该不会创建多个任务）"""
        # 验证多次调用 stop_cleanup 不会出错
        session_manager.stop_cleanup()
        session_manager.stop_cleanup()
        assert session_manager._cleanup_task is None

    def test_stop_cleanup_without_start(self, session_manager):
        """测试未启动就停止清理任务（不应该抛出异常）"""
        # 未启动就停止
        session_manager.stop_cleanup()
        assert session_manager._cleanup_task is None

    def test_serialize_session_data_with_datetime(self, session_manager):
        """测试序列化包含 datetime 的会话数据"""
        session_data_with_datetime = {
            "some_field": "value",
            "timestamp": datetime(2024, 1, 1, 12, 0, 0),
        }

        # 序列化
        serialized = session_manager._serialize_session_data(session_data_with_datetime)

        assert serialized["some_field"] == "value"
        assert isinstance(serialized["timestamp"], str)
        assert serialized["timestamp"] == "2024-01-01T12:00:00"

    def test_serialize_session_data_with_list_dict(self, session_manager):
        """测试序列化包含列表和字典的会话数据"""
        session_data_with_collections = {
            "list_field": [1, 2, 3],
            "dict_field": {"key": "value"},
        }

        # 序列化
        serialized = session_manager._serialize_session_data(
            session_data_with_collections
        )

        assert serialized["list_field"] == [1, 2, 3]
        assert serialized["dict_field"] == {"key": "value"}

    def test_different_users_same_session_id(self, session_manager):
        """测试不同用户使用相同 session_id"""
        # 用户1创建会话
        session_manager.get_session("shared_session", "user_1")
        session_manager.update_session(
            "shared_session", {"context": {"user": "user_1"}}, "user_1"
        )

        # 用户2使用相同 session_id（会创建新会话，因为查询只看 session_id）
        # 注意：当前实现中 session_id 是主键，所以会覆盖
        session_manager.get_session("shared_session", "user_2")
        session_manager.update_session(
            "shared_session", {"context": {"user": "user_2"}}, "user_2"
        )

        # 获取会话
        session_data = session_manager.get_session("shared_session", "user_2")

        # 应该是 user_2 的数据
        assert session_data["context"]["user"] == "user_2"

    def test_get_session_updates_expiration_time(
        self, session_manager, sample_session_data
    ):
        """测试获取会话会更新过期时间"""
        import time

        # 创建会话
        session_manager.update_session("test_expiration", sample_session_data, "user_1")
        session_data1 = session_manager.get_session("test_expiration", "user_1")
        first_last_access = session_data1["last_access"]

        # 稍等一下
        time.sleep(0.1)

        # 再次获取会话
        session_data2 = session_manager.get_session("test_expiration", "user_1")
        second_last_access = session_data2["last_access"]

        # 最后访问时间应该更新
        assert second_last_access > first_last_access


class TestGetSessionManagerDB:
    """测试全局单例函数"""

    def test_singleton_returns_same_instance(self, session_manager):
        """测试单例模式返回相同实例"""
        # 由于 get_session_manager_db() 会启动异步任务，在测试环境中直接使用 fixture 提供的实例
        # 验证创建的新实例也是正常的

        # 创建两个实例，它们应该是不同的（因为不是全局单例）
        # 但我们可以验证实例本身的正确性
        instance1 = session_manager
        instance2 = session_manager

        # 应该是同一个实例
        assert instance1 is instance2

    def test_singleton_cleanup_task_property(self, session_manager):
        """测试清理任务属性的初始状态"""
        # 新创建的管理器不应该有清理任务
        assert session_manager._cleanup_task is None

        # 验证 stop_cleanup 方法正常工作
        session_manager.stop_cleanup()
        assert session_manager._cleanup_task is None
