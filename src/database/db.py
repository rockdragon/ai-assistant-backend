from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from src.app.utils import Utils
from src.config.config import Config


# the base class of all entities
class Base(DeclarativeBase):
    pass


# ---- 2. 创建 engine ----
DATABASE_URL = f"sqlite:///{Utils.get_root_path()}/{Config.get('DATABASE_URL')}"
engine = create_engine(DATABASE_URL, echo=True)

# ---- 3. 创建 Session 工厂（2.0风格）----
SessionLocal = sessionmaker(engine, expire_on_commit=False)

def init_db():
    # ---- 1. 创建表 ----
    Base.metadata.create_all(engine)
