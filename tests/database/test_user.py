import pytest
from src.database.db import init_db
from src.database.user import UserDal


@pytest.fixture
def setup_db():
    init_db()



def test_add_admin(setup_db):
    """测试新增管理员"""
    user_id = "e0483369-4bc3-42af-b18e-9f0e3452c2cc"
    email = "moyerock@gmail.com"
    name = "mo ye"
    platform = "google"
    user1 = UserDal.create_user(platform, user_id, email, name)

    user2 = UserDal.get_user(user_id, platform)
    assert user2 is not None
    assert user1.id == user2.id

    UserDal.authorize(user2.id)
    user2 = UserDal.get_user(user_id, platform)
    assert user2.authorized == True

    UserDal.revoke(user2.id)
    user2 = UserDal.get_user(user_id, platform)
    assert user2.authorized == False


