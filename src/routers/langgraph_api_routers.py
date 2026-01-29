# src/routers/conversation_api_routers.py
import base64
import tempfile
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import Optional, Dict, Any
from src.app.utils import Utils
from src.app.logger import logger
from src.services.langgraph.conversation_service import get_conversation_agent
from src.database.user import UserDal
from src.app.responses import ResponseType, Responses
from src.services.openai_service import speech_to_text, text_to_speech

conversation_router = APIRouter(prefix="/api/langgraph", tags=["langgraph"])


class ChatRequest(BaseModel):
    user_input: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    type: str
    data: Dict[str, Any]
    session_id: str


@conversation_router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    マルチターン対話インターフェース

    初回の対話では session_id を指定する必要はなく、システムが自動的に生成して返却します。
    2回目以降の対話では、同一の session_id を付与することでコンテキストを維持します。

    対応している会話タイプ：
    1. 通常会話：「今日は天気がいいですね」
    2. 音楽推薦：「気分があまり良くないので、音楽を聴きたい」
    3. 企業評価：「Google の面接を受けました」
    4. 企業比較：「この2社はどう選べばいいですか」
    5. 課題リマインド：「最近提出期限が近い課題を調べてください」
    """
    try:
        agent = get_conversation_agent()

        # session_id が指定されていない場合は、新しく生成する
        session_id = request.session_id or Utils.new_session_id()

        result = await agent.chat(
            user_input=request.user_input,
            session_id=session_id
        )

        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])

        return ChatResponse(
            type=result.get("type", "unknown"),
            data=result,
            session_id=session_id
        )
    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=500, detail=str(e))


@conversation_router.get("/session/{session_id}")
async def get_session_info(session_id: str):
    """获取会话信息（用于调试）"""
    try:
        agent = get_conversation_agent()
        info = await agent.get_session_info(session_id)
        return info
    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=500, detail=str(e))


@conversation_router.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """清除会话"""
    try:
        agent = get_conversation_agent()
        await agent.clear_session(session_id)
        return {"message": f"Session {session_id} cleared"}
    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=500, detail=str(e))


@conversation_router.get("/health")
async def health_check():
    """健康检查"""
    try:
        agent = get_conversation_agent()
        return {"status": "healthy", "service": "conversation"}
    except Exception as e:
        logger.exception(e)
        return {"status": "not_ready", "service": "conversation"}


@conversation_router.get("/workflow/visualize")
async def visualize_workflow():
    """可视化工作流"""
    from fastapi.responses import Response

    try:
        agent = get_conversation_agent()
        png_data = agent.app.get_graph().draw_mermaid_png()
        return Response(content=png_data, media_type="image/png")
    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=500, detail=str(e))


# ========== Web fronted oriented ==========
@conversation_router.websocket("/web/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    logger.info(f"{Utils.get_timestamp_by_now()} - socket.accept()")

    try:
        while True:
            # always JSON, with user identity
            data_with_identity = await ws.receive_json()
            user_id = data_with_identity.get('user_id')
            platform = data_with_identity.get('platform')
            audio_chunk = data_with_identity.get('audio_chunk')  # base64 encoded string
            location = data_with_identity.get('location')  # geolocation
            logger.info(f"received: user_id: {user_id}, platform: {platform}, "
                        f"audio_chunk size: {len(audio_chunk)} location: {location}")

            # authenticate
            user = UserDal.get_user(user_id, platform)
            if not user:
                logger.info(f"user was not exists!")
                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeError,
                    "",
                    "user not exists!",
                    "",
                    "",
                ))
                continue

            if not user.authorized:
                logger.info(f"user was not authorized!")
                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeError,
                    "",
                    "user was not be authorized, please contact admin!",
                    "",
                    "",
                    user.character,
                ))
                continue

            # it should be a ECHO when audio_chunk be empty
            if not audio_chunk:
                logger.info(f"audio_chunk was empty, then ECHO!")
                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeEcho,
                    "",
                    "",
                    "",
                    "",
                    user.character,
                ))
                continue

            # keep conversation_id always
            conversation_id = user.conversation_id
            if not conversation_id:
                # every connection has a unique conversation_id
                conversation_id = Utils.new_session_id()
                logger.info(f"[conversation_id] create new: {conversation_id}")
                # update it to DB
                UserDal.set_user_conversation_id(user_id, platform, conversation_id)
            else:
                logger.info(f"[conversation_id] find it in DB: {conversation_id}")

            # decode audio data
            data = base64.b64decode(audio_chunk)
            logger.info(f"webm audio length: {len(data)}")

            # 每次接到片段，保存到临时文件
            with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
                tmp.write(data)
                tmp.flush()
                audio_path = tmp.name

            # OpenAI transcriptions 识别
            user_text = speech_to_text(audio_path)

            if not user_text.strip():
                logger.info("got nothing from speech_to_text(), continue...")
                continue

            # send recognized user_text
            await ws.send_json(Responses.chat_response(
                ResponseType.ResponseTypeSelfWords,
                user_text,
                "",
                "",
                conversation_id,
                user.character,
            ))

            # GPT reply
            agent = get_conversation_agent()
            reply_object = await agent.chat(
                user_input=user_text,
                session_id=conversation_id
            )
            reply_type = reply_object.get('type')

            # talk or others
            if reply_type == 'talk':
                reply_text = reply_object.get("reply")

                # TTS synthesis
                out_path = text_to_speech(reply_text, user.character)
                encoded_path = Utils.encode_file_path(out_path)

                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeAIWords,
                    user_text,
                    reply_text,
                    f"/api/audio/{encoded_path}",
                    conversation_id,
                    user.character,
                    reply_object.get("reply_translation"),
                    reply_object.get("suggestion"),
                    reply_object.get("suggestion_translation"),
                ))
            elif reply_type == 'music.recommend':
                reply_text = reply_object.get("description")

                # TTS synthesis
                # out_path = text_to_speech(reply_text, user.character)
                # encoded_path = Utils.encode_file_path(out_path)

                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeAIWords,
                    user_text,
                    reply_text,
                    "",
                    # f"/api/audio/{encoded_path}",
                    conversation_id,
                    user.character,
                    music_recommendation=reply_object,
                    mcp=True,
                ))
            elif reply_type == 'notion':
                reply_url = reply_object.get("url")

                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeAIWords,
                    user_text,
                    reply_url,
                    "",
                    conversation_id,
                    user.character,
                    mcp=True,
                ))
            elif reply_type == 'company.rating':
                company_rating = reply_object.get("company_rating")
                reply_text = reply_object.get("description")

                # TTS synthesis
                # out_path = text_to_speech(reply_text, user.character)
                # encoded_path = Utils.encode_file_path(out_path)

                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeAIWords,
                    user_text,
                    reply_text,
                    "",
                    # f"/api/audio/{encoded_path}",
                    conversation_id,
                    user.character,
                    company_rating=company_rating,
                    mcp=True,
                ))
            elif reply_type == 'company.comparison':
                recommendation = reply_object.get("recommendation")
                comparison_summary = reply_object.get("comparison_summary")
                detailed_analysis = reply_object.get("detailed_analysis")

                # TTS synthesis
                # out_path = text_to_speech(recommendation, user.character)
                # encoded_path = Utils.encode_file_path(out_path)

                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeAIWords,
                    user_text,
                    recommendation,
                    "",
                    # f"/api/audio/{encoded_path}",
                    conversation_id,
                    user.character,
                    company_comparison={
                        "comparison_summary": comparison_summary,
                        "detailed_analysis": detailed_analysis,
                    },
                    mcp=True,
                ))
            elif reply_type == 'kadai.reminder':
                kadai_result = reply_object.get("kadai_result", [])
                num_of_kadai = len(kadai_result)
                reply_text = f"未完了の課題が {num_of_kadai} 件あります。" if num_of_kadai else '未完了の課題はありません。'
                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeAIWords,
                    user_text,
                    reply_text,
                    "",
                    conversation_id,
                    user.character,
                    kadai_result=kadai_result,
                    mcp=True,
                ))

    except WebSocketDisconnect:
        logger.warning("⚠️ WebSocket disconnected by client")
    except Exception as e:
        logger.exception(e)
    finally:
        try:
            logger.warning("⚠️ WebSocket was closed by finally procedure.")
            await ws.close(code=1000)
        except Exception:
            pass
        logger.info("WebSocket connection closed successfully.")
