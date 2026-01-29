# src/agents/langgraph/mcp_client.py
import httpx
from typing import List, Dict, Any, Optional
from src.app.logger import logger


class MCPClient:
    def __init__(self, base_url: str, token: str | None = None):
        self.base_url = base_url
        self.session_id: Optional[str] = None

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",  # 重要：FastMCP の動作に必要です
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"

        self.client = httpx.AsyncClient(
            base_url=base_url,
            headers=headers,
            timeout=30.0,
            follow_redirects=True,
        )

    async def initialize(self):
        """initialize MCP session，get session_id from the response header"""
        payload = {
            "jsonrpc": "2.0",
            "id": 0,  # 0から開始
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",  # 注意：FastMCPはこのバージョン番号が必要です
                "capabilities": {
                    "tools": {}  # ツールをサポートすることを宣言
                },
                "clientInfo": {
                    "name": "langgraph-client",
                    "version": "1.0"
                }
            }
        }

        # 初期化リクエストを送信
        resp = await self.client.post("", json=payload)

        if resp.status_code != 200:
            raise RuntimeError(
                f"Initialize failed: {resp.status_code}, body={resp.text}"
            )

        # レスポンスヘッダーからセッションIDを取得（注意：大文字小文字を区別しないように取得）
        session_id = (
                resp.headers.get("mcp-session-id") or
                resp.headers.get("Mcp-Session-Id") or
                resp.headers.get("MCP-Session-Id")
        )

        if not session_id:
            raise RuntimeError(
                f"No session ID in response headers. Headers: {dict(resp.headers)}"
            )

        self.session_id = session_id
        logger.debug(f"✓ MCP session initialized: {self.session_id}")

        # 初期化完了通知を送信（重要なステップ）
        await self._send_initialized_notification()

    async def _send_initialized_notification(self):
        """サーバーへ初期化完了通知（notification）を送信する"""
        payload = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
            # 注意：これは通知（notification）であるため、IDフィールドは不要
        }

        # セッションIDをヘッダーに含めて送信
        resp = await self.client.post(
            "",
            json=payload,
            headers={"Mcp-Session-Id": self.session_id}
        )

        if resp.status_code != 200:
            logger.debug(f"Warning: initialized notification failed: {resp.status_code}")
        else:
            logger.debug("✓ Sent initialized notification")

    async def _post(self, payload: dict):
        """セッションIDを含めてリクエストを送信する"""
        if not self.session_id:
            raise RuntimeError("MCP session not initialized. Call initialize() first.")

        # セッションIDをヘッダーに渡す（ボディではなくヘッダーで管理）
        resp = await self.client.post(
            "",
            json=payload,
            headers={"Mcp-Session-Id": self.session_id}
        )

        if resp.status_code != 200:
            raise RuntimeError(
                f"MCP request failed: {resp.status_code}, body={resp.text}"
            )

        return resp.json()

    async def list_tools(self) -> List[Dict[str, Any]]:
        """ツール一覧の配列を返す"""
        response = await self._post({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {},
        })

        # ツール配列を抽出
        if "result" in response and "tools" in response["result"]:
            return response["result"]["tools"]

        logger.debug(f"Warning: No tools found in response: {response}")
        return []

    async def call_tool(self, name: str, arguments: dict) -> Any:
        """ツールを実行し、結果を返す"""
        response = await self._post({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments,
            },
        })

        # 実行結果を抽出
        if "result" in response:
            # FastMCPの返却値は通常 result.content 内に格納される
            result = response["result"]
            if isinstance(result, dict) and "content" in result:
                # extract the first text in the content array
                content = result.get("content", [])
                if content and isinstance(content, list):
                    return content[0].get("text", content)
            return result
        elif "error" in response:
            raise RuntimeError(f"MCP tool error: {response['error']}")

        return response

    async def close(self):
        await self.client.aclose()
