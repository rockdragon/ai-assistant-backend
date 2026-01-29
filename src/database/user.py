from sqlalchemy import Column, Integer, String, Boolean, update, PrimaryKeyConstraint
from src.database.db import Base, SessionLocal
from src.app.constants import Constants


class User(Base):
    __tablename__ = "users"

    user_id = Column(String,index=True)  # required (according to provider ) identity_id from Supabase
    platform = Column(String, index=True) # required (Gmail/Apple/Github/Linkedin/Reddit/X/Spotify) provider from Supabase
    name = Column(String) # required (nickname)
    email = Column(String) # optional
    authorized = Column(Boolean, default=False) # get authorized for the API?
    character = Column(String, default="ash") # audio character of AI
    conversation_id =  Column(String, default='') # one user with one conversation_id

    PrimaryKeyConstraint(user_id, platform) #


class UserDal(object):
    @staticmethod
    def create_user(platform: str, user_id: str, email: str, name: str):
        user = User(platform = platform, user_id = user_id, email=email, name=name)
        with SessionLocal() as session:
            session.add(user)
            session.commit()
            session.refresh(user)
            return user

    @staticmethod
    def get_user(user_id: str, platform: str) -> User:
        with SessionLocal() as session:
            return session.query(User).filter(User.user_id == user_id and User.platform == platform).first()

    @staticmethod
    def set_user_conversation_id(user_id: str, platform: str, conversation_id):
        with SessionLocal() as session:
            stmt = (
                update(User)
                .where(User.user_id == user_id and User.platform == platform)
                .values(conversation_id=conversation_id)
            )
            session.execute(stmt)
            session.commit()


    @staticmethod
    def authorize(user_id: str, platform: str):
        with SessionLocal() as session:
            stmt = (
                update(User)
                .where(User.user_id == user_id and User.platform == platform)
                .values(authorized = True)
            )
            session.execute(stmt)
            session.commit()

    @staticmethod
    def revoke(user_id: str, platform: str):
        with SessionLocal() as session:
            stmt = (
                update(User)
                .where(User.user_id == user_id and User.platform == platform)
                .values(authorized=False)
            )
            session.execute(stmt)
            session.commit()

    @staticmethod
    def get_all_users():
        with SessionLocal() as session:
            result = session.query(User.name, User.user_id, User.platform, User.authorized, User.character).all()
            return [dict(row._mapping) for row in result]

    @staticmethod
    def change_character(user_id: str, platform: str, character: str):
        with SessionLocal() as session:
            stmt = (
                update(User)
                .where(User.user_id == user_id and User.platform == platform)
                .values(character=character)
            )
            session.execute(stmt)
            session.commit()