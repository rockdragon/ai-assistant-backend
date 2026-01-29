import yaml
from pathlib import Path

# 全局配置对象
_config = None

def load_config(path: str = "src/config/dev.yaml"):
    """初始化配置，只应在程序启动时调用一次"""
    global _config
    if _config is None:
        with open(Path(path), "r", encoding="utf-8") as f:
            _config = yaml.safe_load(f)
    return _config

def get_config():
    """获取当前全局配置（之后全局使用）"""
    global _config
    if _config is None:
        raise RuntimeError("Config not initialized. Call load_config() first.")
    return _config


if __name__ == "__main__":
    config = load_config()
    if config:
        print('DATABASE_URL == ', config["DATABASE_URL"])
        print('DEBUG_MODE == ', config["DEBUG_MODE"])

