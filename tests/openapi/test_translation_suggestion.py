import json

import pytest
from src.config.config import Config
from src.services.openai_service import init_openai, gen_conversation_id, get_openai_reply
from dotenv import load_dotenv

conversation_id = ""


@pytest.fixture
def setup_env():
    global conversation_id
    load_dotenv()
    Config.load_config()
    init_openai()
    conversation_id = gen_conversation_id()


def translate(text):
    prompt = (f'对于 {text}, 请给出一个回复：日语内容A。然后，根据日语内容A，给出对应的建议回复内容B（也是日语）。最后，请按这个格式来给出回复： '
              f'{{"reply": "回复的日语内容A", "reply_translation": {{"English": "回复的日语内容A翻译成英语的内容", "Chinese": "回复的日语内容A翻译成中文的内容", "Korean": "回复的日语内容A翻译成韩语的内容"}},'
              f'"suggestion": "日语内容A对应的建议回复内容B", "suggestion_translation": {{"English": "日语内容A对应的建议回复内容B翻译成英语的内容", "Chinese": "日语内容A对应的建议回复内容B翻译成中文的内容", "Korean": "日语内容A对应的建议回复内容B翻译成韩语的内容"}}}}')
    text = get_openai_reply(prompt, conversation_id)
    return text


def test_run_tasks(setup_env):
    text = "今日は面接を受けましたが、多分落ちましたよね。"
    result = translate(text)
    reply = json.loads(result)
    print(f"\nreply: {reply.get('reply')} "
          f"\ntranslations: {reply.get('reply_translation')}"
          f"\nsuggestion: {reply.get('suggestion')}"
          f"\nsuggestion_translation: {reply.get('suggestion_translation')}")
    return reply
