# src/services/langgraph/conversation_service.py
from fastapi import FastAPI
from src.agents.langgraph.mcp_client import MCPClient
from src.agents.langgraph.conversation_agent import ConversationAgent
from src.config.config import Config
from src.app.constants import Constants
from src.app.logger import logger
from contextlib import asynccontextmanager


conversation_agent: ConversationAgent = None


async def initialize_conversation_agent() -> ConversationAgent:
    """初始化对话 Agent"""
    global conversation_agent

    logger.info("Initializing Conversation Agent Service...")
    # 初始化 MCP 客户端
    mcp_client = MCPClient(
        base_url=Config.get("MCP_SERVER_URL"),
        token=Config.get(Constants.API_INVOKE_TOKEN),
    )
    await mcp_client.initialize()

    # 创建 Agent
    conversation_agent = ConversationAgent(
        openai_api_key=Config.get("OPENAI_API_KEY"),
        mcp_client=mcp_client
    )

    logger.info("✓ Conversation Agent Service initialized")
    return conversation_agent


async def cleanup_langgraph_service():
    """clean LangGraph service"""
    global conversation_agent
    if conversation_agent:
        await conversation_agent.cleanup()
        logger.info("✓ Conversation Agent Service cleaned up")


@asynccontextmanager
async def conversatino_agent_life_span(app: FastAPI):
    """生命周期管理"""
    try:
        await initialize_conversation_agent()
        yield
    except Exception as exc:
        logger.exception(exc)
    finally:
        await cleanup_langgraph_service()


def get_conversation_agent() -> ConversationAgent:
    """获取对话 Agent"""
    if conversation_agent is None:
        raise RuntimeError("Conversation agent not initialized")
    return conversation_agent