# src/agents/langgraph/nodes/kadai_node.py
import json
from src.app.logger import logger
from .base import BaseNode
from langchain_core.messages import SystemMessage, HumanMessage
from src.agents.langgraph.conversation_state import ConversationState


class KadaiNode(BaseNode):
    async def __call__(self, state: ConversationState) -> ConversationState:
        try:
            # インヴォーク： unfinished_assignments（MCPサーバーにて）
            result = await self.mcp_client.call_tool(
                "unfinished_assignments",
                {}
            )

            data = json.loads(result)

            return {
                "output": {
                    "type": "kadai.reminder",
                    "kadai_result": data
                }
            }
        except Exception as e:
            return {"error": f"Kadai handler error: {str(e)}"}