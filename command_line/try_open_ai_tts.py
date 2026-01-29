import os

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
__OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

openai_client = OpenAI(
    api_key=__OPENAI_API_KEY
)

text = "あら、楽しそうですね！キャベツや麺、キノコを使った料理はおいしいですよね。例えば、野菜たっぷりのスープや炒め物など、いろいろな料理ができますね。どんな料理を作りたいですか？"

voices = [
'alloy',
'ash',
'ballad',
'coral',
'echo',
'fable',
'nova',
'onyx',
'sage',
'shimmer'
]

for voice in voices:
    speech = openai_client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice=voice,
        input=text
    )
    with open(f"/Users/moye/Desktop/{voice}.mp3", "wb") as f:
        f.write(speech.read())