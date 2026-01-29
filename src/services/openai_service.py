import json
import io, wave, tempfile
from openai import OpenAI
from src.app.logger import logger
from src.config.config import Config
from src.app.constants import Constants
from src.app.utils import Utils

_openai_client = None
_mcp_tool = None

def init_openai():
    global _openai_client
    global _mcp_tool
    __OPENAI_API_KEY = Config.get("OPENAI_API_KEY")
    if _openai_client is None:
        _openai_client = OpenAI(
            api_key=__OPENAI_API_KEY
        )


# 创建 CONVERSATION ID
def gen_conversation_id():
    conversation = _openai_client.conversations.create()
    return conversation.id


# Whisper 转文字
def speech_to_text(audio_path):
    logger.info(f"[audio_path]: {audio_path}")
    # result = __MODEL.transcribe(audio_path, language="ja")
    # user_text = result["text"]
    with open(audio_path, "rb") as f:
        transcript = _openai_client.audio.transcriptions.create(
            model="whisper-1",  # large-v3-turbo
            file=f,
            language="ja"
        )
    user_text = transcript.text
    print("识别文字:", user_text)

    return user_text


# OpenAI Response API generate reply
def get_openai_reply(user_text, system_prompt, conversation_id):
    response = _openai_client.responses.create(
        model="gpt-4o-mini",
        # model="gpt-4o",
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text}
        ],
        conversation=conversation_id,
        tools=[
            {
                "type": "mcp",
                "server_label": "jp_speaking_assistant_mcp",
                "server_url": Config.get("MCP_SERVER_URL"),
                "require_approval": "never",
                "authorization": Config.get(Constants.API_INVOKE_TOKEN),
            }
        ]
    )
    reply = response.output_text.strip()
    return reply


# TTS generate audio speech
def text_to_speech(text, character:str = "ash"):
    filename = tempfile.mktemp(suffix=".wav")
    logger.info(f"[text_to_speech] generating: {filename}")
    speech = _openai_client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice=character,
        input=text
    )
    with open(filename, "wb") as f:
        f.write(speech.read())
    return filename


# PCM 音频数据转 WAV
def pcm_to_wav(pcm_data: bytes, sample_rate=16000, num_channels=1):
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wf:
        wf.setnchannels(num_channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)
    buffer.seek(0)
    return buffer.getvalue()


# 获取指定内容的回复，及该回复的若干语种的翻译
# return: {"reply":"", "English":"", "Chinese":""}
def get_openai_reply_with_translations_n_suggestion(text, translate_conversation_id):
    # prompt = (
    # f'你是一位日语对话老师。你需要根据用户的话语进行判断：'
    # f'1. 如果是普通的话语，请给出一个回复：日语内容A。然后，根据日语内容A，给出对应的建议回复内容B（也是日语）。最后，请按这个格式来给出回复： '
    # f'{{"type": "talk", "reply": "回复的日语内容A", "reply_translation": {{"English": "回复的日语内容A翻译成英语的内容", "Chinese": "回复的日语内容A翻译成中文的内容", "Korean": "回复的日语内容A翻译成韩语的内容"}},'
    # f'"suggestion": "日语内容A对应的建议回复内容B", "suggestion_translation": {{"English": "日语内容A对应的建议回复内容B翻译成英语的内容", "Chinese": "日语内容A对应的建议回复内容B翻译成中文的内容", "Korean": "日语内容A对应的建议回复内容B翻译成韩语的内容"}}}}'
    # f'2. 如果这句话包含了”保存会话、保存内容“之类的请求，则用可用的 MCP 工具创建 notion 笔记而不是普通会话回复，在调用成功后，请按这个格式来回复：'
    # f'{{"type": "notion", "url": "调用返回结果里的 url"}}')

    prompt = Utils.load_file("prompt_engineering/prompt.md")
    reply = get_openai_reply(text, prompt, translate_conversation_id)
    return json.loads(reply)
