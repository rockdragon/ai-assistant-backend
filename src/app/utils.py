import base64
import time
import uuid
import bcrypt
import os
import toml
from pathlib import Path
from datetime import datetime
from src.app.constants import Constants


class Utils(object):
    @staticmethod
    def encode_file_path(f: str):
        return base64.b64encode(f.encode('utf-8')).decode('utf-8')

    @staticmethod
    def now_datetime_string():
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def decode_file_path(bs: str):
        return str(base64.b64decode(bs), 'utf-8')

    @staticmethod
    def user_uuid():
        return str(uuid.uuid4())

    @staticmethod
    def get_timestamp_by_now():
        return int(time.time()*1000)

    @staticmethod
    def delay(seconds):
        return time.sleep(seconds)

    @staticmethod
    def encrypt_passwd(passwd:str) -> str:
        return bcrypt.hashpw(passwd.encode('utf-8'), Constants.FIXED_SALT).decode('utf-8')

    @staticmethod
    def check_passwd(passwd:str, passwd_encrypted:str) -> bool :
        return bcrypt.checkpw(passwd.encode('utf-8'), passwd_encrypted.encode())

    @staticmethod
    def get_root_path():
        return Path(os.path.dirname(os.path.abspath(__file__))).parent.parent

    @staticmethod
    def load_file(file_path):
        return Path(file_path).read_text()

    @staticmethod
    def get_app_version():
        result_unknown = "Unknown"
        project_root = Utils.get_root_path()
        pyproject_path = project_root / "pyproject.toml"

        if not pyproject_path.exists():
            return result_unknown  # Or raise an error, depending on your needs

        with open(pyproject_path, "r") as f:
            pyproject_data = toml.load(f)

        if "project" in pyproject_data and "version" in pyproject_data["project"]:
            return pyproject_data["project"]["version"]

        return result_unknown

    @staticmethod
    def new_session_id():
        return str(uuid.uuid4())
