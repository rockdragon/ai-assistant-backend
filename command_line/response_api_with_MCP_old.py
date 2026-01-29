import os
import json
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path


# INIT
def get_root_path():
    return Path(os.path.dirname(os.path.abspath(__file__))).parent

dotenv_file_Path = f"{get_root_path()}/.env.development"
load_dotenv(dotenv_path=dotenv_file_Path, override=True)

# OPENAI
__OPENAI_API_KEY = os.environ.get("_JP_SPEAKING_APP_OPENAI_API_KEY")
openai_client = OpenAI(
    api_key=__OPENAI_API_KEY
)

def get_openai_replay(user_text, system_prompt, conversation_id):
    response = openai_client.responses.create(
        model="gpt-4o-mini",
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text}
        ],
        conversation=conversation_id,
        tools=[
            {
                "type": "mcp",
                "server_label": "jp_speaking_assistant_mcp",
                "server_url": "https://mcp.moye.me/mcp",
                "require_approval": "never",
                "authorization": os.environ.get("_JP_SPEAKING_APP_API_INVOKE_TOKEN"),
            }
        ]
    )
    reply = response.output_text.strip()
    return reply

def get_openai_reply_with_translations_n_suggestion(text, conversation_id):
    prompt = (
    f'你是一位日语对话老师。你需要根据用户的话语进行判断：'
    f'1. 如果是普通的话语，请给出一个回复：日语内容A。然后，根据日语内容A，给出对应的建议回复内容B（也是日语）。最后，请按这个格式来给出回复： '
    f'{{"type": "talk", "reply": "回复的日语内容A", "reply_translation": {{"English": "回复的日语内容A翻译成英语的内容", "Chinese": "回复的日语内容A翻译成中文的内容", "Korean": "回复的日语内容A翻译成韩语的内容"}},'
    f'"suggestion": "日语内容A对应的建议回复内容B", "suggestion_translation": {{"English": "日语内容A对应的建议回复内容B翻译成英语的内容", "Chinese": "日语内容A对应的建议回复内容B翻译成中文的内容", "Korean": "日语内容A对应的建议回复内容B翻译成韩语的内容"}}}}'
    f'2. 如果这句话包含了”保存会话、保存内容“之类的请求，则用可用的 MCP 工具创建 notion 笔记而不是普通会话回复，在调用成功后，请按这个格式来回复：'
    f'{{"type": "notion", "url": "调用返回结果里的 url"}}')

    reply = get_openai_replay(text, prompt, conversation_id)
    return json.loads(reply)


def talk_in_round(round: int, text: str):
    result = get_openai_reply_with_translations_n_suggestion(text, conversation.id)
    print(f"☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲ Round {round}　の返事：")
    print(result)

if __name__ == "__main__":
    conversation = openai_client.conversations.create()

    talk_in_round(1, "こんにちは！自己紹介してください。")
    talk_in_round(2, "それで、今日はどうだったの？")
    talk_in_round(3, "今までの会話を保存してください！")

