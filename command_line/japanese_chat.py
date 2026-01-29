import os
import openai
import whisper
import sounddevice as sd
from scipy.io.wavfile import write
from TTS.api import TTS
from dotenv import load_dotenv


# global variables
OPENAI_API_KEY = ''
SPEAKER_ID = 0  # 0/1 不同音色
model = None
tts = None


def init():
    # load .env
    load_dotenv()

    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
    # print(OPENAI_API_KEY)
    openai.api_key = OPENAI_API_KEY

    # Whisper 模型
    model = whisper.load_model("small")  # small/base 均可

    # TTS 模型
    tts = TTS("tts_models/ja/kokoro/tacotron2-DDC")  # 使用日语


# 录音函数
def record_audio(duration=5, fs=16000, filename="temp/input.wav"):
    print(f"请开始说话（录音 {duration} 秒）...")
    recording = sd.rec(int(duration * fs), samplerate=fs, channels=1)
    sd.wait()
    write(filename, fs, recording)
    print("录音完成！")
    return filename

# Whisper 转文字
def speech_to_text(audio_path):
    text = ''
    try:
        result = model.transcribe(audio_path, language="ja")
        text = result["text"]
        print("识别文字:", text)
    except Exception as e:
        if os.path.exists(audio_path):
            os.remove(audio_path)
        raise
    finally:
        return text

# GPT 生成回复
def generate_reply(user_text):
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "あなたは優しい日本語の会話練習相手です。"},
            {"role": "user", "content": user_text}
        ]
    )
    reply = response.choices[0].message.content
    return reply

# TTS 生成语音
def text_to_speech(text, filename="output.wav"):
    tts.tts_to_file(text, speaker_id=SPEAKER_ID, file_path=filename)
    print(f"语音已生成: {filename}")
    # 播放语音
    # playsound(filename)


def demo():
    print("Starting service...")
    init()
    audio_file = record_audio()
    user_text = speech_to_text(audio_file)
    # reply_text = generate_reply(user_text)
    # text_to_speech(reply_text)


# if __name__ == "__main__":
#     audio_file = record_audio()
#     user_text = speech_to_text(audio_file)
#     reply_text = generate_reply(user_text)
#     text_to_speech(reply_text)
