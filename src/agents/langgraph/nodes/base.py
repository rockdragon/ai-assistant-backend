# src/agents/langgraph/nodes/base.py
from langchain_openai import ChatOpenAI
from ..mcp_client import MCPClient

class BaseNode:
    def __init__(self, llm: ChatOpenAI, mcp_client: MCPClient):
        self.llm = llm
        self.mcp_client = mcp_client