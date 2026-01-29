import os
import yaml
from pathlib import Path
from dotenv import load_dotenv
from src.app.logger import logger
from src.app.utils import Utils

# global static configuration instance
_config = None


class Config(object):
    @staticmethod
    def load_config():
        """初始化配置，只应在程序启动时调用一次"""
        env = os.getenv("FASTAPI_ENV", "development")
        root_dir = Utils.get_root_path()
        load_dotenv(dotenv_path=f"{root_dir}/.env.{env}", override=True)
        running_mode = os.environ.get("_JP_SPEAKING_APP_RUNNING_MODE", "development")
        logger.info(f"[RUNNING_MODE] {running_mode}")
        config_path = f"{root_dir}/src/config/{running_mode}.yaml"

        global _config
        if _config is None:
            with open(Path(config_path), "r", encoding="utf-8") as f:
                _config = yaml.safe_load(f)

        if _config:
            _config['OPENAI_API_KEY'] = os.environ.get("_JP_SPEAKING_APP_OPENAI_API_KEY")
            _config['API_INVOKE_TOKEN'] = os.environ.get("_JP_SPEAKING_APP_API_INVOKE_TOKEN")
            _config['MCP_SERVER_URL'] = os.environ.get("_JP_SPEAKING_APP_MCP_SERVER_URL")
            _config['RUNNING_MODE'] = running_mode

            logger.info(f"[DEBUG_MODE] {_config['DEBUG_MODE']}")
        return _config

    @staticmethod
    def instance():
        """获取当前全局配置（之后全局使用）"""
        global _config
        if _config is None:
            Config.load_config()
            # raise RuntimeError("Config not initialized. Call load_config() first.")
        return _config

    @staticmethod
    def get(key: str):
        global _config
        if _config is None:
            Config.load_config()
            # raise RuntimeError("Config not initialized. Call load_config() first.")
        return _config[key]

    @staticmethod
    def set(key: str, value):
        global _config
        if _config is None:
            Config.load_config()
            # raise RuntimeError("Config not initialized. Call load_config() first.")
        _config[key] = value
