from enum import StrEnum


class Constants(object):
    SECOND = 1000
    MB = 1024 * 1024
    KB = 1024
    FIXED_SALT = b'$2b$12$0NLEpRqa48vcy8QS8/XVPO'
    API_INVOKE_TOKEN = 'API_INVOKE_TOKEN'

    # Access-Control-Allow-Origin
    origins = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://192.168.0.2:3000",
        "https://app.moye.me",
    ]