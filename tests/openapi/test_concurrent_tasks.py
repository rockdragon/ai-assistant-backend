import asyncio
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


async def do_task(target_lang, text):
    prompt = f"请用语言 {target_lang} 翻译: {text}, 回复直接给结果，不要有多余的说明文字"
    reply = get_openai_reply(prompt, conversation_id)
    return {"target_lang": target_lang, "reply": reply}


@pytest.mark.asyncio
async def test_run_tasks(setup_env):
    text = "今日はとても寒いです。"
    target_langs = ["English", "Chinese"]
    tasks = [do_task(target_lang, text) for target_lang in target_langs]
    results = await asyncio.gather(*tasks)
    print(f"\nresults: \n{results}")
    return {"results": results}