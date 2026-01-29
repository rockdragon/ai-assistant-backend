# src/agents/langgraph/nodes/music_node.py
import json
from langchain_core.messages import SystemMessage, HumanMessage
from src.app.logger import logger
from .base import BaseNode
from ..conversation_state import ConversationState


class MusicNode(BaseNode):
    async def __call__(self, state: ConversationState) -> ConversationState:
        """音楽のおすすめ"""
        user_input = state["user_input"]
        context = state.get("context", {})
        recommended_tracks = state.get("recommended_tracks", [])
        messages = state.get("messages", [])

        # 型安全な処理
        if not isinstance(recommended_tracks, list):
            recommended_tracks = []

        valid_tracks = []
        for track in recommended_tracks:
            if isinstance(track, dict):
                valid_tracks.append(track)
            elif isinstance(track, str):
                try:
                    parsed = json.loads(track)
                    if isinstance(parsed, dict):
                        valid_tracks.append(parsed)
                except:
                    pass

        # おすすめ履歴の曲名一覧
        history_songs = []
        for t in valid_tracks[-10:]:
            song_name = t.get("song") or t.get("name") or "Unknown"
            history_songs.append(song_name)

        system_prompt = """あなたは音楽レコメンドの専門家です。
タスク：ユーザーの感情／リクエスト／過去の推薦履歴に基づき、最適な1曲を推薦してください。

[厳格なルール]：
1. 以下のリストにすでに含まれている楽曲を推薦することは**絶対に禁止**です：{history}
2. 感情が同じであっても、できる限り異なるアーティストや異なる音楽ジャンルの楽曲を推薦してください。
3. 推薦理由は、ユーザーの現在の状況に合わせて微調整してください。

コンテキスト：
- ユーザーの感情：{emotion}
- これまでに推薦した楽曲：{history}

JSON のみを返してください：
{{
  "artist": "アーティスト名",
  "song": "楽曲名",
  "description": "推薦理由（日本語）"
}}
"""

        prompt = system_prompt.format(
            emotion=context.get("last_emotion", "neutral"),
            history=json.dumps(history_songs, ensure_ascii=False) if history_songs else "なし"
        )

        try:
            result = await self.llm.ainvoke([
                SystemMessage(content=prompt),
                *messages[-4:],
                HumanMessage(content=user_input)
            ])

            data = json.loads(result.content)
            artist = data["artist"]
            song = data["song"]

            logger.debug(f"[DEBUG] Searching Spotify: {artist} - {song}")

            # インヴォーク： search_spotify_track（MCPサーバーにて）
            track_result = await self.mcp_client.call_tool(
                "search_spotify_track",
                {"artist": artist, "song": song}
            )

            logger.debug(f"[DEBUG] Spotify result type: {type(track_result)}")
            logger.debug(f"[DEBUG] Spotify result: {track_result}")

            if isinstance(track_result, str):
                try:
                    track_result = json.loads(track_result)
                except:
                    track_result = {"raw": track_result}

            # おすすめ履歴の更新
            new_recommended = valid_tracks + [track_result]

            return {
                "artist": artist,
                "song": song,
                "music_description": data["description"],
                "track": track_result,
                "recommended_tracks": new_recommended,
                "output": {
                    "type": "music.recommend",
                    "artist": artist,
                    "song": song,
                    "description": data["description"],
                    "track": track_result
                }
            }
        except Exception as e:
            import traceback
            error_msg = f"Music handler error: {str(e)}\n{traceback.format_exc()}"
            logger.exception(error_msg)
            return {"error": error_msg}