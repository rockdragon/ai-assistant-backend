import base64
import tempfile
import httpx
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, StreamingResponse
from src.services.openai_service import speech_to_text, text_to_speech, gen_conversation_id, pcm_to_wav, \
    get_openai_reply_with_translations_n_suggestion
from src.app.logger import logger
from src.app.utils import Utils
from src.app.responses import ResponseType, Responses
from src.database.user import UserDal
from src.app.VOs import UserVO, ChangeCharacterVO
from src.config.config import Config

api_router = APIRouter(
    prefix="/api",  # 路由前缀
    tags=["api"],  # Swagger UI 上显示的标签
)


# Web fronted oriented
@api_router.websocket("/web/ws")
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
            location = data_with_identity.get('location') # geolocation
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
                conversation_id = gen_conversation_id()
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
            reply_object = get_openai_reply_with_translations_n_suggestion(user_text, conversation_id)
            reply_type = reply_object.get('type')

            # talk or notion or music.recommend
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
                out_path = text_to_speech(reply_text, user.character)
                encoded_path = Utils.encode_file_path(out_path)

                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeAIWords,
                    user_text,
                    reply_text,
                    f"/api/audio/{encoded_path}",
                    conversation_id,
                    user.character,
                    music_recommendation = reply_object,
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
                ))
            elif reply_type == 'company.rating':
                company_rating = reply_object.get("company_rating")
                reply_text = reply_object.get("description")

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
                    company_rating = company_rating,
                ))

    except WebSocketDisconnect:
        logger.warning("⚠️ WebSocket disconnected by client")
    except Exception as e:
        logger.exception("❌ /web/ws error occurred")
    finally:
        try:
            logger.warning("⚠️ WebSocket was closed by finally procedure.")
            await ws.close(code=1000)
        except Exception:
            pass
        logger.info("WebSocket connection closed successfully.")


# iOS fronted oriented
@api_router.websocket("/ios/ws")
async def websocket_ios_endpoint(ws: WebSocket):
    await ws.accept()
    logger.info(f"{Utils.get_timestamp_by_now()} - socket.accept()")

    try:
        while True:
            # always JSON, with user identity
            data_with_identity = await ws.receive_json()
            user_id = data_with_identity.get('user_id')
            platform = data_with_identity.get('platform')
            audio_chunk = data_with_identity.get('audio_chunk')  # base64 encoded string
            logger.info(f"received: user_id: {user_id}, platform: {platform}, audio_chunk size: {len(audio_chunk)}")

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
                conversation_id = gen_conversation_id()
                logger.info(f"[conversation_id] create new: {conversation_id}")
                # update it to DB
                UserDal.set_user_conversation_id(user_id, platform, conversation_id)
            else:
                logger.info(f"[conversation_id] find it in DB: {conversation_id}")

            # received chunks can be seemed as a complete blob

            pcm_data = base64.b64decode(audio_chunk)
            logger.info(f"pcm_data length: {len(pcm_data)}")

            # save to temporary dir
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                wav_data = pcm_to_wav(pcm_data)
                tmp.write(wav_data)
                tmp.flush()
                audio_path = tmp.name

            # OpenAI transcriptions recognition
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
            ))

            # GPT reply
            reply_object = get_openai_reply_with_translations_n_suggestion(user_text, conversation_id)
            reply_type = reply_object.get('type')

            # talk or notion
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
            elif reply_type == 'notion':
                reply_url = reply_object.get("url")

                await ws.send_json(Responses.chat_response(
                    ResponseType.ResponseTypeAIWords,
                    user_text,
                    reply_url,
                    "",
                    conversation_id,
                    user.character,
                ))

    except WebSocketDisconnect:
        logger.warning("⚠️ WebSocket disconnected by client")
    except Exception as e:
        logger.exception("❌ /ios/ws error occurred")
    finally:
        try:
            logger.warning("⚠️ WebSocket was closed by finally procedure.")
            await ws.close(code=1000)
        except Exception:
            pass
        logger.info("WebSocket connection closed successfully.")


# audio content
@api_router.get("/audio/{filename}")
async def get_audio(filename: str):
    audio_path = Utils.decode_file_path(filename)
    logger.debug(f'[get_audio] decoded audio path: {audio_path}')
    return FileResponse(audio_path)


# user login
@api_router.post("/user/login")
async def user_login(user: UserVO):
    userInDB = UserDal.get_user(user.user_id, user.platform)
    if userInDB:
        # if user record already exists, clear its conversation_id
        UserDal.set_user_conversation_id(user.user_id, user.platform, '')
        return Responses.error_response("user already exists!")

    UserDal.create_user(user.platform, user.user_id, user.email, user.name)
    return Responses.ok_response()

# change audio charactor for user
@api_router.post("/user/change_character")
async def user_change_character(vo: ChangeCharacterVO):
    userInDB = UserDal.get_user(vo.user_id, vo.platform)
    if not userInDB:
        return Responses.error_response("user not exists!")

    UserDal.change_character(vo.user_id, vo.platform, vo.character)
    return Responses.ok_response()
