# src/agents/langgraph/nodes/company_rating_node.py
import json
from src.app.logger import logger
from .base import BaseNode
from langchain_core.messages import SystemMessage, HumanMessage
from src.agents.langgraph.conversation_state import ConversationState


class CompanyRatingNode(BaseNode):
    async def __call__(self, state: ConversationState) -> ConversationState:
        """处理公司评价"""
        company_name = state.get("company_name")
        companies_discussed = state.get("companies_discussed", [])

        # 类型检查和清理
        if not isinstance(companies_discussed, list):
            companies_discussed = []

        valid_companies = []
        for comp in companies_discussed:
            if isinstance(comp, dict):
                valid_companies.append(comp)
            elif isinstance(comp, str):
                try:
                    parsed = json.loads(comp)
                    if isinstance(parsed, dict):
                        valid_companies.append(parsed)
                except:
                    pass

        if not company_name:
            return {"error": "No company name provided"}

        try:
            logger.debug(f"[DEBUG] Fetching rating for company: {company_name}")

            # 调用 MCP 工具获取公司评分
            rating_result = await self.mcp_client.call_tool(
                "company_rating",
                {"company_name": company_name}
            )

            logger.debug(f"[DEBUG] Rating result type: {type(rating_result)}")

            # 确保是字典
            if isinstance(rating_result, str):
                try:
                    rating_result = json.loads(rating_result)
                except:
                    rating_result = {"raw": rating_result}

            # 用 LLM 生成评价描述
            system_prompt = """企業の評価データに基づき、日本語で柔らかく客観的な評価文を生成してください。

評価データ：
{rating_data}

JSONのみを返してください：{{"description": "日本語の評価文"}}
"""

            result = await self.llm.ainvoke([
                SystemMessage(content=system_prompt.format(
                    rating_data=json.dumps(rating_result, ensure_ascii=False, indent=2)
                ))
            ])

            data = json.loads(result.content)

            # 更新讨论过的公司列表
            new_companies = valid_companies + [{
                "name": company_name,
                "rating": rating_result,
                "description": data["description"]
            }]

            return {
                "company_name": company_name,
                "company_description": data["description"],
                "company_rating": rating_result,
                "companies_discussed": new_companies,  # 确保是列表
                "output": {
                    "type": "company.rating",
                    "description": data["description"],
                    "company_rating": rating_result
                }
            }
        except Exception as e:
            import traceback
            error_msg = f"Company handler error: {str(e)}\n{traceback.format_exc()}"
            logger.exception(error_msg)
            return {"error": error_msg}