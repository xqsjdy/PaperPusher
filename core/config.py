import json
import os

DEFAULT_CONFIG = {
    "daily_count": 5,
    "directions": ["multimodal", "deep learning", "computer vision"]
}


def save_config(config, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=4)


def load_config(path):
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=4)
        return DEFAULT_CONFIG.copy()
    with open(path, "r", encoding="utf-8") as f:
        try:
            config = json.load(f)
        except Exception:
            config = {}
    if "daily_count" not in config:
        config["daily_count"] = 3
    if "directions" not in config or not config["directions"]:
        config["directions"] = []
    save_config(config, path)
    return config
