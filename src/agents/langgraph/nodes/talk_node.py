# src/agents/langgraph/nodes/talk_node.py
import json
from .base import BaseNode
from langchain_core.messages import SystemMessage, HumanMessage
from src.agents.langgraph.conversation_state import ConversationState


class TalkNode(BaseNode):
    async def __call__(self, state: ConversationState) -> ConversationState:
        """普通の会話"""
        user_input = state["user_input"]
        context = state.get("context", {})
        messages = state.get("messages", [])

        system_prompt = """あなたは日本語の会話教師です。
タスク：
1. ユーザーの入力に基づいて日本語の返信（reply）を生成する  
2. 提案用の返信（suggestion）を提供する  
3. 上記2つをそれぞれ English / Chinese / Korean に翻訳する  

特別ルール：
- 感情表現（気分が落ち込んでいる、とても嬉しい、少し退屈 など）が含まれる場合、「音楽を少し聴いてみますか？」と尋ねる  
- 面接／選考／説明会に言及している場合、「どの会社か伺ってもいいですか？」と尋ねる  

JSON のみを返す：
{
  "reply": "日本語の返信",
  "reply_translation": {"English": "", "Chinese": "", "Korean": ""},
  "suggestion": "日本語の提案",
  "suggestion_translation": {"English": "", "Chinese": "", "Korean": ""},
  "update_context": {"asked_for_music": false, "asked_for_company": false}
}
"""

        result = await self.llm.ainvoke([
            SystemMessage(content=system_prompt),
            *messages[-10:],  # conversation window
            HumanMessage(content=user_input)
        ])

        try:
            data = json.loads(result.content)

            # コンテクストを更新
            new_context = context.copy()
            new_context.update(data.get("update_context", {}))

            return {
                "reply": data["reply"],
                "reply_translation": data["reply_translation"],
                "suggestion": data["suggestion"],
                "suggestion_translation": data["suggestion_translation"],
                "context": new_context,
                "output": {
                    "type": "talk",
                    "reply": data["reply"],
                    "reply_translation": data["reply_translation"],
                    "suggestion": data["suggestion"],
                    "suggestion_translation": data["suggestion_translation"]
                }
            }
        except Exception as e:
            return {"error": f"Talk handler error: {str(e)}"}