from enum import StrEnum
from typing import Optional, Dict, Any


class ResponseType(StrEnum):
    ResponseTypeSelfWords = "SELF"
    ResponseTypeAIWords = "AI"
    ResponseTypeEcho = "ECHO"
    ResponseTypeError = "ERROR"


class Responses(object):
    @staticmethod
    def chat_response(rs: ResponseType, user_text: str, reply_text: str, audio_url: str, conversation_id: str,
                      character="ash", reply_translation = {}, suggestion: str = "", suggestion_translation = {},
                      music_recommendation = {}, company_rating = {}, company_comparison={}, kadai_result=[], mcp=False):
        return {
            "response_type": rs,
            "user_text": user_text,
            "reply_text": reply_text,
            "audio_url": audio_url,
            "character": character,
            "conversation_id": conversation_id,
            "reply_translation": reply_translation,
            "suggestion": suggestion,
            "suggestion_translation": suggestion_translation,
            "music_recommendation": music_recommendation,
            "company_rating": company_rating,
            "company_comparison": company_comparison,
            "kadai_result": kadai_result,
            "mcp": mcp,
        }

    @staticmethod
    def field_and_value_response(field: str, info: str):
        return {field: info}

    @staticmethod
    def ok_response():
        return Responses.field_and_value_response("status", "ok")

    @staticmethod
    def error_response(err: str):
        return Responses.field_and_value_response("error", err)
