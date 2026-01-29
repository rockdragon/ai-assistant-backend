# src/agents/langgraph/conversation_agent.py
import copy
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph
from langchain_openai import ChatOpenAI
from src.app.logger import logger
from .conversation_state import ConversationState
from .mcp_client import MCPClient
from .nodes.talk_node import TalkNode
from .nodes.music_node import MusicNode
from .nodes.company_rating_node import CompanyRatingNode
from .nodes.company_comparison_node import CompanyComparisonNode
from .nodes.kadai_node import KadaiNode
from .nodes.intent_router_node import IntentRouterNode
from .session_manager import get_session_manager


class ConversationAgent:
    def __init__(self, openai_api_key: str, mcp_client: MCPClient):
        # resources & tools
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            api_key=openai_api_key,
            temperature=0.7
        )
        self.mcp_client = mcp_client

        # build
        self.app: CompiledStateGraph = self._build_graph()

    # ========== ワークフローのグラフの構成 ==========
    def _build_graph(self) -> CompiledStateGraph:
        """LangGraphのワークフロー"""
        workflow = StateGraph(ConversationState)

        # ノードの導入
        self.intent_router_node = IntentRouterNode(self.llm, self.mcp_client)
        self.talk_node = TalkNode(self.llm, self.mcp_client)
        self.music_node = MusicNode(self.llm, self.mcp_client)
        self.company_rating_node = CompanyRatingNode(self.llm, self.mcp_client)
        self.company_comparison_node = CompanyComparisonNode(self.llm, self.mcp_client)
        self.kadai_node = KadaiNode(self.llm, self.mcp_client)

        # ノードの追加
        workflow.add_node("router", self.intent_router_node)
        workflow.add_node("talk", self.talk_node)
        workflow.add_node("music", self.music_node)
        workflow.add_node("company", self.company_rating_node)
        workflow.add_node("comparison", self.company_comparison_node)
        workflow.add_node("kadai", self.kadai_node)

        # 入り口
        workflow.add_edge(START, "router")

        # ルータにより意思決定
        workflow.add_conditional_edges(
            "router",
            self._route_by_intent,
            {
                "talk": "talk",
                "music": "music",
                "company": "company",
                "comparison": "comparison",
                "kadai": "kadai"
            }
        )

        # すべてのブランチが終るべきだ
        workflow.add_edge("talk", END)
        workflow.add_edge("music", END)
        workflow.add_edge("company", END)
        workflow.add_edge("comparison", END)
        workflow.add_edge("kadai", END)

        return workflow.compile()

    # ========== インテントにより意思決定 ==========
    def _route_by_intent(self, state: ConversationState) -> Literal["talk", "music", "company", "comparison", "kadai"]:
        """インテントとノードのマッピング"""
        intent = state.get("intent", "talk")

        route_map = {
            "music.recommend": "music",
            "company.rating": "company",
            "company.comparison": "comparison",
            "kadai.reminder": "kadai"
        }

        route = route_map.get(intent, "talk")
        logger.debug(f"[DEBUG] Routing to: {route}")
        return route

    # ========== API ==========
    async def chat(self, user_input: str, session_id: str, session_manager=None) -> dict:
        """ユーザー入力を処理します（マルチターン対話に対応）"""
        if session_manager is None:
            session_manager = get_session_manager()

        # 1. 過去のセッション状態を取得
        session = session_manager.get_session(session_id)

        # 2. 参照の影響を防ぐため、セッションデータをディープコピー
        initial_state = {
            "user_input": user_input,
            "messages": copy.deepcopy(session.get("messages", [])),
            "context": copy.deepcopy(session.get("context", {})),
            "recommended_tracks": copy.deepcopy(session.get("recommended_tracks", [])),
            "companies_discussed": copy.deepcopy(session.get("companies_discussed", []))
        }

        logger.debug(f"[DEBUG] Session {session_id} - Initial state:")
        logger.debug(f"  - Messages count: {len(initial_state['messages'])}")
        logger.debug(f"  - Recommended tracks: {len(initial_state['recommended_tracks'])}")
        logger.debug(f"  - Context: {initial_state['context']}")

        # 3. 処理フローを実行
        result = await self.app.ainvoke(initial_state)

        if result.get("error"):
            return {"error": result["error"], "session_id": session_id}

        # 4. 最新データのみを保持するようセッション状態を更新
        session_manager.update_session(session_id, {
            "messages": result.get("messages", [])[-20:],  # 最近の20件
            "context": result.get("context", {}),
            "recommended_tracks": result.get("recommended_tracks", [])[-10:],  # 最近の10曲
            "companies_discussed": result.get("companies_discussed", [])[-10:],  # 最近の10社
        })

        logger.debug(f"[DEBUG] Session {session_id} - Updated state:")
        logger.debug(f"  - Messages count: {len(result.get('messages', []))}")
        logger.debug(f"  - Recommended tracks: {len(result.get('recommended_tracks', []))}")
        logger.debug(f"  - Companies discussed: {len(result.get('companies_discussed', []))}")

        # 5. 処理結果を返却
        output = result.get("output", {})
        output["session_id"] = session_id
        return output

    # ========== Session management ==========
    async def get_session_info(self, session_id: str, session_manager=None) -> dict:
        """获取会话信息（用于调试）"""
        if session_manager is None:
            from src.agents.langgraph.session_manager import get_session_manager
            session_manager = get_session_manager()

        session = session_manager.get_session(session_id)
        return {
            "session_id": session_id,
            "message_count": len(session["messages"]),
            "context": session["context"],
            "recommended_tracks_count": len(session["recommended_tracks"]),
            "companies_discussed_count": len(session["companies_discussed"]),
            "created_at": session["created_at"].isoformat(),
            "last_access": session["last_access"].isoformat()
        }

    async def clear_session(self, session_id: str, session_manager=None):
        """清除会话"""
        if session_manager is None:
            session_manager = get_session_manager()

        session_manager.clear_session(session_id)

    # ========== Dispose ==========
    async def cleanup(self):
        await self.mcp_client.close()
