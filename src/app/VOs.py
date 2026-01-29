from pydantic import BaseModel, Field
from typing import Literal
from typing import Optional


class UserVO(BaseModel):
    user_id: str
    platform: str
    name: str
    email: str


class ChangeCharacterVO(BaseModel):
    user_id: str
    platform: str
    character: str


class ConversationVO(BaseModel):
    role: Literal["AI", "User"] = Field(description="发言用户的类型：AI/User")
    text: str = Field(description="用户的发言")


class ChatRequest(BaseModel):
    message: str
    system_prompt: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    steps: int
    success: bool
