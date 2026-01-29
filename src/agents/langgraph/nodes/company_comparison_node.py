# src/agents/langgraph/nodes/company_comparison_node.py
import json
from src.app.logger import logger
from .base import BaseNode
from langchain_core.messages import SystemMessage, HumanMessage
from src.agents.langgraph.conversation_state import ConversationState


class CompanyComparisonNode(BaseNode):
    async def __call__(self, state: ConversationState) -> ConversationState:
        """处理公司横向比较"""
        companies_to_compare = state.get("companies_to_compare", [])
        companies_discussed = state.get("companies_discussed", [])

        # 类型检查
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

        # 比較用の会社をフィルタリング
        companies_data = []
        for company_name in companies_to_compare:
            # 既存会社の中で探す
            found = next((c for c in valid_companies if c.get("name") == company_name), None)
            if found:
                companies_data.append(found)
            else:
                # 会社のデータがなければ、MCPツールから取得する
                logger.info(f"[DEBUG] Fetching data from MCP for comparison: {company_name}")
                try:
                    rating_result = await self.mcp_client.call_tool(
                        "company_rating",
                        {"company_name": company_name}
                    )

                    if isinstance(rating_result, str):
                        try:
                            rating_result = json.loads(rating_result)
                        except:
                            rating_result = {"raw": rating_result}

                    companies_data.append({
                        "name": company_name,
                        "rating": rating_result,
                        "description": ""
                    })
                except Exception as e:
                    logger.exception(f"[ERROR] Failed to fetch {company_name}: {e}")

        if len(companies_data) < 2:
            return {
                "error": "最低でも2社あれば、比較することができます",
                "output": {
                    "type": "company.comparison",
                    "error": "最低でも2社あれば、比較することができます"
                }
            }

        try:
            # LLMによりレポートを作成
            system_prompt = """あなたは企業分析の専門家です。複数企業の評価データを基に、横断的な比較分析を行ってください。

企業データ：
{companies_data}

タスク：
1. 複数の観点（総合評価、職場環境、給与・福利厚生、成長・将来性など）から比較する
2. 各社の強みと弱みを明確にする
3. 選択に関する提案（どのような求職者に向いているか）を示す
4. 日本語で出力し、客観的・専門的でありつつ、親しみやすいトーンにする

JSON のみを返してください：
{{
  "comparison_summary": "全体的な比較の概要",
  "detailed_analysis": [
    {{
      "company": "会社名",
      "strengths": ["強み1", "強み2"],
      "weaknesses": ["弱み1", "弱み2"],
      "suitable_for": "向いている人材"
    }}
  ],
  "recommendation": "総合的な推奨意見"
}}
"""

            prompt = system_prompt.format(
                companies_data=json.dumps(companies_data, ensure_ascii=False, indent=2)
            )

            result = await self.llm.ainvoke([
                SystemMessage(content=prompt)
            ])

            comparison_result = json.loads(result.content)

            logger.debug(f"[DEBUG] Comparison completed for {len(companies_data)} companies")

            return {
                "comparison_report": comparison_result.get("comparison_summary"),
                "comparison_data": comparison_result,
                "output": {
                    "type": "company.comparison",
                    "companies": [c["name"] for c in companies_data],
                    "comparison_summary": comparison_result.get("comparison_summary"),
                    "detailed_analysis": comparison_result.get("detailed_analysis"),
                    "recommendation": comparison_result.get("recommendation"),
                    "companies_data": companies_data
                }
            }
        except Exception as e:
            logger.exception(e)
            import traceback
            error_msg = f"Comparison handler error: {str(e)}\n{traceback.format_exc()}"
            return {"error": error_msg}