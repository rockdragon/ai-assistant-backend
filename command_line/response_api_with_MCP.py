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


def load_file(file_path):
    return Path(file_path).read_text()


def get_openai_replay(user_text, system_prompt, conversation_id):
    # schema = json.loads(load_file("prompt_engineering/response_format.json"))
    response = openai_client.responses.create(
        # model="gpt-4o-mini",
        model="gpt-4o-standard",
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
        ],
        # text={
        #     "format": schema
        # },
    )
    reply = response.output_text.strip()
    return reply

def get_openai_reply_with_translations_n_suggestion(text, conversation_id):
    prompt = load_file('prompt_engineering/prompt.md')

    reply = get_openai_replay(text, prompt, conversation_id)
    return json.loads(reply)


def talk_in_round(round: int, text: str):
    result = get_openai_reply_with_translations_n_suggestion(text, conversation.id)
    print(f"☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲☲ Round {round}　の返事：")
    print(result)

if __name__ == "__main__":
    conversation = openai_client.conversations.create()

    talk_in_round(1, "こんにちは！")
    talk_in_round(2, "今日は少し落ち込んでいました")
    talk_in_round(3, "落ち着いたジャズでおすすめはありますか？")
    talk_in_round(4, "これよりちょっと盛り上がる感じのもの、ありますか？")
    talk_in_round(5, "今までの会話を保存してください")


