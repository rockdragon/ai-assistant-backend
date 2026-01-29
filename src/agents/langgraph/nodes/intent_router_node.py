# src/agents/langgraph/nodes/intent_router_node.py
import json
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from src.app.logger import logger
from .base import BaseNode
from ..conversation_state import ConversationState


class IntentRouterNode(BaseNode):
    async def __call__(self, state: ConversationState) -> ConversationState:
        """ユーザーの意図を解析し、適切な処理ノードに振り分ける"""
        user_input = state["user_input"]
        messages = state.get("messages", [])
        context = state.get("context", {})
        companies_discussed = state.get("companies_discussed", [])

        # 意図認識プロンプト
        system_prompt = """あなたは意図認識の専門家です。ユーザーの入力と文脈を分析し、ユーザーの意図を判断してください。

想定される意図タイプ：
1. talk - 通常の会話
2. music.recommend - 音楽推薦（感情表現、音楽の明確なリクエスト、曲を変えたい等）
3. company.rating - 企業評価（具体的な会社名、面接、説明会などに言及）
4. company.comparison - 企業の横断的比較（複数社の比較を明確に求める、または2社以上を議論した上で助言を求める場合）
5. kadai.reminder - 課題リマインダー（課題、宿題などに言及）

**重要ルール：company.comparison と判断する条件**
- ユーザーが「比較・対比・どちらが良い・選んでほしい」などの表現を明確に使っている
- または、すでに2社以上の企業について話しており、「どう思う？・アドバイスは？・どれを選ぶべき？」と尋ねている
- これまでに議論された企業数：{companies_count}
- これまでに議論された企業：{companies_list}
- ユーザー入力が中国語でも日本語でも、agent 内部ではすべて日本語を使用すること

コンテキスト情報：
- 前のターンで AI が音楽の要望を尋ねたか：{asked_for_music}
- 前のターンで AI が会社情報を尋ねたか：{asked_for_company}
- ユーザーが前のターンで表した感情：{last_emotion}

返却は JSON 形式のみ：
{{
  "intent": "タイプ",
  "reason": "簡潔な理由",
  "extracted_info": {{}},
  "companies_to_compare": []
}}

extracted_info には以下を含めてもよい：company_name, emotion, music_preference など
"""

        discussed_company_names = [c.get("name") for c in companies_discussed if isinstance(c, dict)]

        prompt = system_prompt.format(
            companies_count=len(discussed_company_names),
            companies_list=", ".join(discussed_company_names) if discussed_company_names else "なし",
            asked_for_music=context.get("asked_for_music", False),
            asked_for_company=context.get("asked_for_company", False),
            last_emotion=context.get("last_emotion", "neutral")
        )

        result = await self.llm.ainvoke([
            SystemMessage(content=prompt),
            *messages[-10:],  # コンテキストウィンドウ (Context Window)
            HumanMessage(content=user_input)
        ])

        try:
            intent_data = json.loads(result.content)
            intent = intent_data.get("intent", "talk")
            extracted_info = intent_data.get("extracted_info", {})
            companies_to_compare = intent_data.get("companies_to_compare", [])

            logger.debug(f"[DEBUG] Intent recognized: {intent}")
            logger.debug(f"  Reason: {intent_data.get('reason')}")
            logger.debug(f"  Companies discussed: {discussed_company_names}")
            logger.debug(f"  Companies to compare: {companies_to_compare}")

            # コンテクストを更新
            new_context = context.copy()
            if "emotion" in extracted_info:
                new_context["last_emotion"] = extracted_info["emotion"]

            # インテントは　comparison　に推定され、かつ会社を指名されないなら、既存の会社らを使う
            if intent == "company.comparison" and not companies_to_compare:
                companies_to_compare = discussed_company_names

            return {
                "intent": intent,
                "context": new_context,
                "company_name": extracted_info.get("company_name"),
                "companies_to_compare": companies_to_compare,
                "messages": [AIMessage(content=f"[Intent: {intent}]")]
            }
        except Exception as e:
            logger.exception(e)
            return {"intent": "talk", "error": str(e)}