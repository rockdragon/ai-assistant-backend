# src/agents/langgraph/conversation_state.py
from typing import TypedDict, Annotated, Literal, Optional, List, Dict, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class ConversationState(TypedDict):
    """会話のステータス"""
    # メッセージの履歴（自動的合併）
    messages: Annotated[List[BaseMessage], add_messages]

    # ユーザーからの入力
    user_input: str

    # インテントのカテゴリ
    intent: Literal[
        "talk",
        "music.recommend",
        "company.rating",
        "company.comparison",
        "kadai.reminder",
        "unknown"
    ]

    # コンテクストの情報（数回の会話用）
    contextvars: Dict[str, Any]  # 例えば：{"last_emotion": "sad", "asked_for_music": True}

    # intent: "talk"
    reply: Optional[str]
    reply_translation: Optional[Dict[str, str]]
    suggestion: Optional[str]
    suggestion_translation: Optional[Dict[str, str]]

    # intent: "music.recommend"
    artist: Optional[str]
    song: Optional[str]
    music_description: Optional[str]
    track: Optional[Dict[str, Any]]
    recommended_tracks: List[Dict[str, Any]]  # お勧めの履歴

    # intent: "company.rating"
    company_name: Optional[str]
    company_description: Optional[str]
    company_rating: Optional[Dict[str, Any]]
    companies_discussed: List[Dict[str, Any]]  # 会社リスト

    # intent: "company.comparison"
    companies_to_compare: List[str]  # 会社リスト（比較用）
    comparison_report: Optional[str]  # 比較の結果のレポート
    comparison_data: Optional[Dict[str, Any]]  # 比較のデータ

    # intent: "kadai.reminder"
    kadai_list: List[Dict[str, Any]]

    # 最終の出力結果
    output: Dict[str, Any]

    # エラー
    error: Optional[str]