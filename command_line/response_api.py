import os
import uuid
from openai import OpenAI
from dotenv import load_dotenv


load_dotenv()

__OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
openai_client = OpenAI(
    api_key=__OPENAI_API_KEY
)


def talk_with_response_api(user_text, conversation_id):
    return openai_client.responses.create(
        model="gpt-4o-mini",
        input=[{"role": "user", "content": user_text}],
        conversation=conversation_id,
    )

if __name__ == "__main__":
    conversation = openai_client.conversations.create()
    response = talk_with_response_api("こんにちは！自己紹介してください。", conversation.id)
    # print(response)
    print(response.output_text)
